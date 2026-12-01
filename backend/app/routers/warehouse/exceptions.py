import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import get_db
from app.core.permissions import require_permission
from app.models.enums import OpsExceptionStatus, OpsExceptionType
from app.models.exceptions import OpsException
from app.models.identity import User
from app.schemas.exceptions import (
    AssignExceptionRequest,
    OpsExceptionDetailOut,
    OpsExceptionListOut,
    ResolveExceptionRequest,
)
from app.services import exceptions as exceptions_service

PAGE_SIZE = 20


def _to_out(exc: OpsException) -> OpsExceptionDetailOut:
    return OpsExceptionDetailOut(
        id=exc.id,
        type=exc.type,
        severity=exc.severity,
        entity_type=exc.entity_type,
        entity_id=exc.entity_id,
        description=exc.description,
        owner_id=exc.owner_id,
        owner_name=exc.owner.name if exc.owner else None,
        status=exc.status,
        resolution=exc.resolution,
        resolved_at=exc.resolved_at,
        created_at=exc.created_at,
    )


def _register_routes(target: APIRouter) -> None:
    @target.get("", response_model=OpsExceptionListOut)
    async def list_ops_exceptions(
        status: OpsExceptionStatus | None = None,
        exception_type: OpsExceptionType | None = None,
        entity_type: str | None = None,
        page: int = Query(default=1, ge=1),
        db: AsyncSession = Depends(get_db),
        _user: User = Depends(require_permission("packages.read")),
    ) -> OpsExceptionListOut:
        rows, total = await exceptions_service.list_exceptions(
            db,
            status=status,
            exception_type=exception_type,
            entity_type=entity_type,
            page=page,
            page_size=PAGE_SIZE,
        )
        return OpsExceptionListOut(
            items=[_to_out(row) for row in rows],
            total=total,
            page=page,
            page_size=PAGE_SIZE,
        )

    @target.get("/{exception_id}", response_model=OpsExceptionDetailOut)
    async def get_ops_exception(
        exception_id: uuid.UUID,
        db: AsyncSession = Depends(get_db),
        _user: User = Depends(require_permission("packages.read")),
    ) -> OpsExceptionDetailOut:
        exc = await db.get(OpsException, exception_id, options=[selectinload(OpsException.owner)])
        if exc is None:
            raise HTTPException(status_code=404, detail="Exception not found")
        return _to_out(exc)

    @target.post("/{exception_id}/assign", response_model=OpsExceptionDetailOut)
    async def assign_ops_exception(
        exception_id: uuid.UUID,
        payload: AssignExceptionRequest,
        db: AsyncSession = Depends(get_db),
        user: User = Depends(require_permission("packages.qc")),
    ) -> OpsExceptionDetailOut:
        try:
            exc = await exceptions_service.assign_exception(
                db,
                exception_id=exception_id,
                owner_id=payload.owner_id or user.id,
                actor_user_id=user.id,
            )
        except exceptions_service.ExceptionNotFoundError as e:
            raise HTTPException(status_code=404, detail=str(e)) from e
        except exceptions_service.InvalidExceptionStateError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e
        return _to_out(exc)

    @target.post("/{exception_id}/resolve", response_model=OpsExceptionDetailOut)
    async def resolve_ops_exception(
        exception_id: uuid.UUID,
        payload: ResolveExceptionRequest,
        db: AsyncSession = Depends(get_db),
        user: User = Depends(require_permission("packages.qc")),
    ) -> OpsExceptionDetailOut:
        try:
            exc = await exceptions_service.resolve_exception(
                db,
                exception_id=exception_id,
                resolution=payload.resolution,
                recovery_action=payload.recovery_action,
                actor_user_id=user.id,
            )
        except exceptions_service.ExceptionNotFoundError as e:
            raise HTTPException(status_code=404, detail=str(e)) from e
        except exceptions_service.InvalidExceptionStateError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e
        return _to_out(exc)


warehouse_router = APIRouter(prefix="/warehouse/exceptions", tags=["warehouse-exceptions"])
admin_router = APIRouter(prefix="/admin/exceptions", tags=["admin-exceptions"])
_register_routes(warehouse_router)
_register_routes(admin_router)
