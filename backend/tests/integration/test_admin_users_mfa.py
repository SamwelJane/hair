from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password
from app.models.enums import UserRole
from app.models.identity import AuditLog, User


async def test_admin_can_reset_another_privileged_users_mfa_with_audited_reason(
    client: AsyncClient, db: AsyncSession, admin_user: User
) -> None:
    target = User(
        email="supplier-mfa-reset@example.com",
        name="Supplier User",
        password_hash=hash_password("supplier-pass-123"),
        role=UserRole.SUPPLIER,
        mfa_secret_encrypted="encrypted-totp-secret",
        mfa_enabled=True,
        mfa_last_counter=57,
        mfa_recovery_code_hashes=["old-recovery-hash"],
    )
    db.add(target)
    await db.commit()
    await db.refresh(target)
    headers = {"Authorization": f"Bearer {create_access_token(admin_user.id)}"}

    response = await client.post(
        f"/admin/users/{target.id}/mfa/reset",
        headers=headers,
        json={"reason": "User replaced a lost authenticator device."},
    )

    assert response.status_code == 200
    assert response.json()["mfa_enabled"] is False
    await db.refresh(target)
    assert target.mfa_secret_encrypted is None
    assert target.mfa_enabled is False
    assert target.mfa_last_counter == 0
    assert target.mfa_recovery_code_hashes == []

    event = (
        await db.execute(select(AuditLog).where(AuditLog.action == "ADMIN_MFA_RESET"))
    ).scalar_one()
    assert event.user_id == admin_user.id
    assert event.entity_id == str(target.id)
    assert event.metadata_json == {"reason": "User replaced a lost authenticator device."}


async def test_admin_cannot_reset_own_mfa_or_supply_blank_reason(
    client: AsyncClient, db: AsyncSession, admin_user: User
) -> None:
    admin_user.mfa_secret_encrypted = "encrypted-totp-secret"
    admin_user.mfa_enabled = True
    await db.commit()
    headers = {"Authorization": f"Bearer {create_access_token(admin_user.id)}"}

    self_reset = await client.post(
        f"/admin/users/{admin_user.id}/mfa/reset",
        headers=headers,
        json={"reason": "Self-service recovery is not allowed."},
    )
    blank_reason = await client.post(
        f"/admin/users/{admin_user.id}/mfa/reset",
        headers=headers,
        json={"reason": "          "},
    )

    assert self_reset.status_code == 400
    assert blank_reason.status_code == 422
