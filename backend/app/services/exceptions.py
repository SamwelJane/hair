import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.enums import OpsExceptionStatus, OpsExceptionType, PackageQCStatus, PackageStatus
from app.models.exceptions import OpsException
from app.models.packages import Package
from app.services.audit import log_audit
from app.services.order_state_machine import sync_order_status_from_packages
from app.services.tracking_events import add_event


class ExceptionNotFoundError(Exception):
    pass


class InvalidExceptionStateError(Exception):
    pass


async def list_exceptions(
    db: AsyncSession,
    *,
    status: OpsExceptionStatus | None = None,
    exception_type: OpsExceptionType | None = None,
    entity_type: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[OpsException], int]:
    stmt = select(OpsException).options(selectinload(OpsException.owner))
    count_stmt = select(func.count()).select_from(OpsException)
    if status is not None:
        stmt = stmt.where(OpsException.status == status)
        count_stmt = count_stmt.where(OpsException.status == status)
    if exception_type is not None:
        stmt = stmt.where(OpsException.type == exception_type)
        count_stmt = count_stmt.where(OpsException.type == exception_type)
    if entity_type:
        stmt = stmt.where(OpsException.entity_type == entity_type)
        count_stmt = count_stmt.where(OpsException.entity_type == entity_type)

    total = await db.scalar(count_stmt) or 0
    stmt = stmt.order_by(OpsException.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    rows = list((await db.execute(stmt)).scalars().all())
    return rows, total


async def assign_exception(
    db: AsyncSession,
    *,
    exception_id: uuid.UUID,
    owner_id: uuid.UUID,
    actor_user_id: uuid.UUID,
) -> OpsException:
    exc = await db.get(OpsException, exception_id, options=[selectinload(OpsException.owner)])
    if exc is None:
        raise ExceptionNotFoundError(f"Exception {exception_id} not found.")
    if exc.status in (OpsExceptionStatus.RESOLVED, OpsExceptionStatus.CLOSED):
        raise InvalidExceptionStateError("Resolved or closed exceptions cannot be reassigned.")

    exc.owner_id = owner_id
    if exc.status == OpsExceptionStatus.OPEN:
        exc.status = OpsExceptionStatus.IN_PROGRESS

    await log_audit(
        db,
        user_id=actor_user_id,
        action="ASSIGN_OPS_EXCEPTION",
        entity_type="OpsException",
        entity_id=str(exc.id),
        metadata={"ownerId": str(owner_id)},
    )
    await db.commit()
    return await db.get(OpsException, exception_id, populate_existing=True, options=[selectinload(OpsException.owner)])  # type: ignore[return-value]


async def resolve_exception(
    db: AsyncSession,
    *,
    exception_id: uuid.UUID,
    resolution: str,
    recovery_action: str,
    actor_user_id: uuid.UUID,
) -> OpsException:
    exc = await db.get(OpsException, exception_id, options=[selectinload(OpsException.owner)])
    if exc is None:
        raise ExceptionNotFoundError(f"Exception {exception_id} not found.")
    if exc.status == OpsExceptionStatus.CLOSED:
        raise InvalidExceptionStateError("Exception is already closed.")

    if recovery_action == "REOPEN_PACKAGE" and exc.entity_type == "Package":
        pkg_id = uuid.UUID(exc.entity_id)
        package = await db.get(Package, pkg_id)
        if package is not None and package.status == PackageStatus.EXCEPTION:
            package.status = PackageStatus.RECEIVED
            package.qc_status = PackageQCStatus.PENDING
            await add_event(
                db,
                package_id=package.id,
                order_id=package.order_id,
                label="Exception Resolved — Returned to QC",
                note=resolution,
                actor_user_id=actor_user_id,
            )

    exc.resolution = resolution
    exc.status = OpsExceptionStatus.CLOSED if recovery_action == "CLOSE_ONLY" else OpsExceptionStatus.RESOLVED
    exc.resolved_at = datetime.now(UTC)
    if exc.owner_id is None:
        exc.owner_id = actor_user_id

    await log_audit(
        db,
        user_id=actor_user_id,
        action="RESOLVE_OPS_EXCEPTION",
        entity_type="OpsException",
        entity_id=str(exc.id),
        metadata={"recoveryAction": recovery_action, "resolution": resolution},
    )
    await db.commit()

    if recovery_action == "REOPEN_PACKAGE" and exc.entity_type == "Package":
        pkg = await db.get(Package, uuid.UUID(exc.entity_id))
        if pkg is not None and pkg.order_id is not None:
            await sync_order_status_from_packages(db, pkg.order_id, actor_user_id=actor_user_id)

    return await db.get(OpsException, exception_id, populate_existing=True, options=[selectinload(OpsException.owner)])  # type: ignore[return-value]
