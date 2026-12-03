import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote
from uuid import UUID

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.enums import UserRole
from app.models.identity import RefreshToken, User
from app.services.audit import log_audit

PRIVILEGED_ROLES = frozenset(role for role in UserRole if role != UserRole.CUSTOMER)
_TOTP_STEP_SECONDS = 30
_TOTP_WINDOW_STEPS = 1
_RECOVERY_CODES_COUNT = 10


class MfaError(Exception):
    pass


def mfa_required_in_environment() -> bool:
    return get_settings().app_env == "production"


def _fernet() -> Fernet:
    settings = get_settings()
    key = settings.mfa_encryption_key
    if not key:
        key = base64.urlsafe_b64encode(hashlib.sha256(settings.jwt_secret.encode()).digest()).decode()
    try:
        return Fernet(key.encode())
    except (ValueError, TypeError) as exc:
        raise RuntimeError("MFA_ENCRYPTION_KEY must be a valid Fernet key.") from exc


def _encrypt_secret(secret: str) -> str:
    return _fernet().encrypt(secret.encode()).decode()


def _decrypt_secret(encrypted: str) -> str:
    try:
        return _fernet().decrypt(encrypted.encode()).decode()
    except (InvalidToken, ValueError) as exc:
        raise MfaError("The stored MFA key cannot be decrypted. Contact an administrator.") from exc


def generate_totp_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def totp_code(secret: str, *, timestamp: int | None = None) -> str:
    counter = int((timestamp if timestamp is not None else time.time()) // _TOTP_STEP_SECONDS)
    normalized = secret.upper()
    normalized += "=" * ((8 - len(normalized) % 8) % 8)
    key = base64.b32decode(normalized, casefold=True)
    digest = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    binary = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return f"{binary % 1_000_000:06d}"


def verified_totp_counter(secret: str, code: str, *, now: int | None = None) -> int | None:
    if len(code) != 6 or not code.isdigit():
        return None
    current_counter = int((now if now is not None else time.time()) // _TOTP_STEP_SECONDS)
    for counter in range(current_counter - _TOTP_WINDOW_STEPS, current_counter + _TOTP_WINDOW_STEPS + 1):
        if hmac.compare_digest(totp_code(secret, timestamp=counter * _TOTP_STEP_SECONDS), code):
            return counter
    return None


def recovery_code_hash(code: str) -> str:
    normalized = "".join(code.split()).replace("-", "").upper()
    return hashlib.sha256(normalized.encode()).hexdigest()


def _new_recovery_codes() -> list[str]:
    return [f"{secrets.token_hex(4).upper()}-{secrets.token_hex(4).upper()}" for _ in range(_RECOVERY_CODES_COUNT)]


async def begin_enrollment(db: AsyncSession, user: User) -> tuple[str, str]:
    if user.role not in PRIVILEGED_ROLES:
        raise MfaError("Multi-factor authentication is reserved for staff and supplier accounts.")
    if user.mfa_enabled:
        raise MfaError("MFA is already enabled for this account. Contact an administrator to reset it.")
    secret = generate_totp_secret()
    user.mfa_secret_encrypted = _encrypt_secret(secret)
    account = quote(user.email, safe="")
    uri = f"otpauth://totp/Hiar%20Business:{account}?secret={secret}&issuer=Hiar%20Business&algorithm=SHA1&digits=6&period=30"
    await log_audit(
        db, user_id=user.id, action="MFA_ENROLLMENT_STARTED", entity_type="User", entity_id=str(user.id)
    )
    await db.commit()
    return secret, uri


async def confirm_enrollment(db: AsyncSession, user: User, code: str) -> list[str]:
    if user.role not in PRIVILEGED_ROLES:
        raise MfaError("Multi-factor authentication is reserved for staff and supplier accounts.")
    if not user.mfa_secret_encrypted:
        raise MfaError("Start MFA enrollment before confirming it.")
    if user.mfa_enabled:
        raise MfaError("MFA is already enabled for this account.")
    secret = _decrypt_secret(user.mfa_secret_encrypted)
    counter = verified_totp_counter(secret, code)
    if counter is None:
        raise MfaError("That authenticator code is not valid. Check your device clock and try again.")
    codes = _new_recovery_codes()
    user.mfa_enabled = True
    user.mfa_last_counter = counter
    user.mfa_recovery_code_hashes = [recovery_code_hash(item) for item in codes]
    await log_audit(
        db, user_id=user.id, action="MFA_ENABLED", entity_type="User", entity_id=str(user.id)
    )
    await db.commit()
    await db.refresh(user)
    return codes


async def verify_login_code(db: AsyncSession, user_id: UUID, code: str | None) -> bool:
    if not code:
        return False
    user = await db.scalar(select(User).where(User.id == user_id).with_for_update())
    if user is None or not user.mfa_enabled or not user.mfa_secret_encrypted:
        return False
    secret = _decrypt_secret(user.mfa_secret_encrypted)
    counter = verified_totp_counter(secret, code)
    if counter is not None:
        if counter <= user.mfa_last_counter:
            return False
        user.mfa_last_counter = counter
        await db.commit()
        return True

    candidate = recovery_code_hash(code)
    stored_codes = list(user.mfa_recovery_code_hashes or [])
    match_index = next((idx for idx, stored in enumerate(stored_codes) if hmac.compare_digest(candidate, stored)), None)
    if match_index is None:
        return False
    stored_codes.pop(match_index)
    user.mfa_recovery_code_hashes = stored_codes
    await log_audit(
        db, user_id=user.id, action="MFA_RECOVERY_CODE_USED", entity_type="User", entity_id=str(user.id)
    )
    await db.commit()
    return True


async def reset_enrollment(
    db: AsyncSession,
    user: User,
    *,
    actor_user_id: UUID | None,
    reason: str,
    action: str = "ADMIN_MFA_RESET",
    audit_metadata: dict | None = None,
) -> None:
    """Clear MFA and revoke all bearer/refresh sessions in the same transaction."""
    from datetime import UTC, datetime

    user.mfa_secret_encrypted = None
    user.mfa_enabled = False
    user.mfa_last_counter = 0
    user.mfa_recovery_code_hashes = []
    user.session_version += 1
    now = datetime.now(UTC)
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    metadata = {"reason": reason.strip()}
    if audit_metadata:
        metadata.update(audit_metadata)
    await log_audit(
        db,
        user_id=actor_user_id,
        action=action,
        entity_type="User",
        entity_id=str(user.id),
        metadata=metadata,
    )
