import uuid
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.deps import get_db, require_strict_admin
from app.models.enums import UserRole
from app.models.identity import User
from app.schemas.admin_users import AdminUserOut, CreateUserRequest, ResetMfaRequest
from app.services import users as users_service
from app.services import mfa as mfa_service
from app.services.notifications.email import send_email

log = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/users", tags=["admin-users"], dependencies=[Depends(require_strict_admin)])


def _to_out(user: User) -> AdminUserOut:
    return AdminUserOut(
        id=user.id,
        email=user.email,
        name=user.name,
        role=user.role,
        is_active=user.is_active,
        assigned_country_code=user.assigned_country_code,
        preferred_locale=user.preferred_locale,
        preferred_country_code=user.preferred_country_code,
        mfa_enabled=user.mfa_enabled,
    )


@router.get("", response_model=list[AdminUserOut])
async def list_users(db: AsyncSession = Depends(get_db)) -> list[AdminUserOut]:
    users = (await db.execute(select(User).order_by(User.created_at.desc()))).scalars().all()
    return [_to_out(u) for u in users]


@router.post("", response_model=AdminUserOut, status_code=201)
async def create_user(
    payload: CreateUserRequest, db: AsyncSession = Depends(get_db), admin: User = Depends(require_strict_admin)
) -> AdminUserOut:
    try:
        user = await users_service.create_user(
            db,
            email=payload.email,
            name=payload.name,
            role=payload.role,
            password=payload.password,
            assigned_country_code=payload.assigned_country_code,
            preferred_locale=payload.preferred_locale,
            actor_user_id=admin.id,
        )
    except users_service.EmailAlreadyRegisteredError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return _to_out(user)


@router.post("/{user_id}/toggle-active", response_model=AdminUserOut)
async def toggle_active(
    user_id: uuid.UUID, db: AsyncSession = Depends(get_db), admin: User = Depends(require_strict_admin)
) -> AdminUserOut:
    try:
        user = await users_service.toggle_user_active(db, user_id, actor_user_id=admin.id)
    except users_service.CannotDeactivateSelfError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except users_service.UserNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except users_service.CannotDeactivateLastMfaAdminError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return _to_out(user)


@router.post(
    "/{user_id}/mfa/reset",
    response_model=AdminUserOut,
    responses={
        status.HTTP_400_BAD_REQUEST: {"model": dict[str, str], "description": "MFA reset is not allowed"},
        status.HTTP_404_NOT_FOUND: {"model": dict[str, str], "description": "User was not found"},
        status.HTTP_409_CONFLICT: {"model": dict[str, str], "description": "The account has no MFA enrollment"},
    },
)
async def reset_user_mfa(
    user_id: uuid.UUID,
    payload: ResetMfaRequest,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_strict_admin),
) -> AdminUserOut:
    target = await db.scalar(select(User).where(User.id == user_id).with_for_update())
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if target.id == admin.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot reset your own MFA enrollment.")
    if target.role == UserRole.CUSTOMER:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Customer accounts do not use staff MFA.")
    if not target.mfa_enabled and not target.mfa_secret_encrypted:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="MFA has not been enrolled for this account.")

    await mfa_service.reset_enrollment(
        db,
        target,
        actor_user_id=admin.id,
        reason=payload.reason,
    )
    await db.commit()
    if get_settings().resend_api_key:
        try:
            await send_email(
                target.email,
                subject="Your Hiar Business MFA was reset",
                html=(
                    "<p>An administrator reset the multi-factor authentication enrollment on your account.</p>"
                    "<p>Your current sessions have been signed out. Sign in again and set up MFA before using staff tools. "
                    "If you did not expect this, contact your system administrator.</p>"
                ),
            )
        except Exception:  # noqa: BLE001 - recovery is committed; alert can be followed up operationally
            log.warning("Could not deliver the MFA reset notice for user id %s.", target.id)
    else:
        log.warning("MFA reset notice email is not configured for user id %s.", target.id)
    await db.refresh(target)
    return _to_out(target)
