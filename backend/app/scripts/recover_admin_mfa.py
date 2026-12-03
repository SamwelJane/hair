"""Controlled break-glass MFA recovery for an active administrator.

Run only from the protected deployment/control-plane shell after the two-person
approval in docs/ADMIN_MFA_RECOVERY.md. This is not an HTTP login bypass.
"""

import argparse
import asyncio
import logging
import uuid

from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import async_session_factory
from app.models.enums import UserRole
from app.models.identity import User
from app.services import mfa as mfa_service
from app.services.notifications.email import send_email

log = logging.getLogger(__name__)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Reset a locked-out administrator's MFA enrollment.")
    parser.add_argument("--user-id", required=True, help="UUID of the active administrator account")
    parser.add_argument("--ticket", required=True, help="Approved incident/change reference")
    parser.add_argument("--operator", required=True, help="Name or staff ID of the operator running recovery")
    parser.add_argument("--approved-by", required=True, help="Different approver name or staff ID")
    parser.add_argument("--confirm", action="store_true", help="Confirm this approved break-glass action")
    return parser


async def _recover(args: argparse.Namespace) -> None:
    if not args.confirm:
        raise SystemExit("Pass --confirm only after completing the documented two-person checks.")
    if not args.ticket.strip() or not args.operator.strip() or not args.approved_by.strip():
        raise SystemExit("Ticket, operator, and approver are required for the audit record.")
    if args.operator.strip().casefold() == args.approved_by.strip().casefold():
        raise SystemExit("The operator and approver must be two different people.")
    try:
        user_id = uuid.UUID(args.user_id)
    except ValueError as exc:
        raise SystemExit("--user-id must be a valid UUID.") from exc

    async with async_session_factory() as db:
        target = await db.scalar(select(User).where(User.id == user_id).with_for_update())
        if target is None or target.role != UserRole.ADMIN or not target.is_active:
            raise SystemExit("The target must be an existing, active ADMIN account.")
        if not target.mfa_enabled and not target.mfa_secret_encrypted:
            raise SystemExit("The target account has no MFA enrollment to recover.")

        await mfa_service.reset_enrollment(
            db,
            target,
            actor_user_id=None,
            reason=f"Approved break-glass recovery under ticket {args.ticket.strip()}",
            action="ADMIN_MFA_BREAK_GLASS_RESET",
            audit_metadata={
                "ticket": args.ticket.strip(),
                "operator": args.operator.strip(),
                "approvedBy": args.approved_by.strip(),
            },
        )
        await db.commit()
        target_email = target.email

    settings = get_settings()
    if not settings.resend_api_key or settings.resend_api_key in {"placeholder", "your-resend-api-key"}:
        print("Recovery completed. Send the account owner a security notice through a verified channel.")
        return

    try:
        await send_email(
            target_email,
            subject="Your Hiar Business MFA was reset",
            html=(
                "<p>A controlled emergency recovery reset the multi-factor authentication on your account.</p>"
                "<p>All current sessions were signed out. Sign in with your password and set up MFA again. "
                "If you did not expect this, contact the system owner immediately.</p>"
            ),
        )
    except Exception as exc:  # noqa: BLE001 - the reset is committed; use the runbook's manual notice fallback
        log.warning("Could not send the post-recovery security notice (%s).", type(exc).__name__)
        print("Recovery completed. Send the account owner a security notice through a verified channel.")
        return
    print("Recovery completed. Sessions were revoked; the administrator must enroll in MFA again.")


def main() -> None:
    asyncio.run(_recover(_parser().parse_args()))


if __name__ == "__main__":
    main()
