import hashlib
import hmac
import logging
import re
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.security import hash_password
from app.integrations.cloudinary_client import delete_image
from app.integrations.meta_whatsapp import send_template_message
from app.models.chat import ChatMessage, ChatThread
from app.models.customs import CustomsDeclaration
from app.models.enums import ExternalShipmentStatus, PackageStatus, ReviewStatus
from app.models.exceptions import OpsException
from app.models.external_shipments import ExternalShipment
from app.models.identity import Address, AuditLog, DataSubjectRequest, RefreshToken, User
from app.models.orders import Order, Review
from app.models.packages import Package
from app.models.payments import Payment
from app.models.privacy import ExternalShipmentErasureChallenge
from app.models.tracking_events import TrackingEvent
from app.services.audit import log_audit
from app.services.notifications.email import send_email

log = logging.getLogger(__name__)

ERASURE_CODE_TTL_MINUTES = 10
ERASURE_CODE_MAX_ATTEMPTS = 5


class PrivacyRequestError(Exception):
    pass


async def create_erasure_request(db: AsyncSession, user: User) -> DataSubjectRequest:
    existing = await db.scalar(
        select(DataSubjectRequest).where(
            DataSubjectRequest.user_id == user.id,
            DataSubjectRequest.status == "PENDING",
        )
    )
    if existing is not None:
        raise PrivacyRequestError("An account erasure request is already awaiting review.")
    request = DataSubjectRequest(user_id=user.id, status="PENDING")
    db.add(request)
    await db.flush()
    await log_audit(
        db,
        user_id=user.id,
        action="ACCOUNT_ERASURE_REQUESTED",
        entity_type="DataSubjectRequest",
        entity_id=str(request.id),
    )
    await db.commit()
    await db.refresh(request)
    return request


def normalize_contact(contact: str) -> tuple[str, str] | None:
    value = contact.strip()
    if "@" in value:
        normalized = value.casefold()
        if len(normalized) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", normalized):
            return None
        return "email", normalized
    digits = re.sub(r"\D", "", value)
    if len(digits) < 7 or len(digits) > 15:
        return None
    return "phone", digits


def _contact_matches(shipment: ExternalShipment, channel: str, normalized_contact: str) -> bool:
    if channel == "email":
        return bool(shipment.customer_email) and hmac.compare_digest(
            shipment.customer_email.strip().casefold(), normalized_contact
        )
    recorded_digits = re.sub(r"\D", "", shipment.customer_phone or "")
    return bool(recorded_digits) and hmac.compare_digest(recorded_digits, normalized_contact)


def _can_deliver_code(channel: str) -> bool:
    settings = get_settings()
    if channel == "email":
        return bool(settings.resend_api_key and settings.resend_api_key not in {"placeholder", "your-resend-api-key"})
    return bool(
        settings.meta_whatsapp_token
        and settings.meta_whatsapp_phone_number_id
        and settings.meta_whatsapp_privacy_otp_template
        and settings.meta_whatsapp_token not in {"placeholder", "your-whatsapp-token"}
    )


def _code_digest(challenge_id: uuid.UUID, code: str) -> str:
    secret = get_settings().jwt_secret.encode("utf-8")
    return hmac.new(secret, f"external-erasure:{challenge_id}:{code}".encode(), hashlib.sha256).hexdigest()


async def start_external_shipment_erasure(
    db: AsyncSession,
    *,
    tracking_number: str,
    contact: str,
) -> tuple[uuid.UUID, tuple[str, str, str] | None]:
    """Return an opaque handle regardless of whether lookup and verification match.

    The second tuple is (channel, recorded destination, raw code) and is only
    returned to the HTTP layer for short-lived background delivery.
    """
    now = datetime.now(UTC)
    pruned = await db.execute(
        delete(ExternalShipmentErasureChallenge).where(
            or_(
                ExternalShipmentErasureChallenge.used_at.is_not(None),
                ExternalShipmentErasureChallenge.expires_at <= now,
            )
        )
    )
    if pruned.rowcount:
        await db.commit()
    opaque_id = uuid.uuid4()
    parsed_contact = normalize_contact(contact)
    if parsed_contact is None or len(tracking_number.strip()) > 64:
        return opaque_id, None

    channel, normalized_contact = parsed_contact
    tracking = tracking_number.strip().upper()
    shipment = await db.scalar(
        select(ExternalShipment).where(ExternalShipment.tracking_number == tracking)
    )
    if shipment is None or not _contact_matches(shipment, channel, normalized_contact):
        return opaque_id, None

    if not _can_deliver_code(channel):
        return opaque_id, None

    now = datetime.now(UTC)
    await db.execute(
        delete(ExternalShipmentErasureChallenge).where(
            ExternalShipmentErasureChallenge.external_shipment_id == shipment.id,
            or_(
                ExternalShipmentErasureChallenge.used_at.is_not(None),
                ExternalShipmentErasureChallenge.expires_at <= now,
            ),
        )
    )
    code = f"{secrets.randbelow(100_000_000):08d}"
    challenge = ExternalShipmentErasureChallenge(
        id=opaque_id,
        external_shipment_id=shipment.id,
        delivery_channel=channel,
        code_hash=_code_digest(opaque_id, code),
        expires_at=now + timedelta(minutes=ERASURE_CODE_TTL_MINUTES),
    )
    db.add(challenge)
    await db.commit()
    destination = shipment.customer_email if channel == "email" else shipment.customer_phone
    if not destination:
        return opaque_id, None
    return opaque_id, (channel, destination, code)


async def deliver_external_erasure_code(channel: str, destination: str, code: str) -> None:
    """Best-effort delivery after the generic HTTP response has been sent."""
    try:
        if channel == "email":
            await send_email(
                destination,
                subject="Verify your Hiar Business privacy request",
                html=(
                    "<p>Use this one-time code to verify a shipment privacy request:</p>"
                    f"<p><strong>{code}</strong></p>"
                    f"<p>The code expires in {ERASURE_CODE_TTL_MINUTES} minutes. "
                    "If you did not request this, you can ignore this message.</p>"
                ),
            )
        else:
            settings = get_settings()
            await send_template_message(
                destination,
                settings.meta_whatsapp_privacy_otp_template or "",
                language_code="en_US",
                components=[{"type": "body", "parameters": [{"type": "text", "text": code}]}],
            )
    except Exception as exc:  # noqa: BLE001 - do not log destination or code
        log.warning("External-shipment privacy verification delivery failed (%s).", type(exc).__name__)


async def verify_external_shipment_erasure(
    db: AsyncSession,
    *,
    challenge_id: uuid.UUID,
    code: str,
) -> bool:
    challenge = await db.scalar(
        select(ExternalShipmentErasureChallenge)
        .where(ExternalShipmentErasureChallenge.id == challenge_id)
        .with_for_update()
    )
    now = datetime.now(UTC)
    if (
        challenge is None
        or challenge.used_at is not None
        or challenge.expires_at <= now
        or challenge.attempt_count >= ERASURE_CODE_MAX_ATTEMPTS
    ):
        return False

    challenge.attempt_count += 1
    expected = _code_digest(challenge.id, code)
    if not hmac.compare_digest(challenge.code_hash, expected):
        if challenge.attempt_count >= ERASURE_CODE_MAX_ATTEMPTS:
            challenge.used_at = now
        await db.commit()
        return False

    challenge.used_at = now
    shipment = await db.scalar(
        select(ExternalShipment)
        .where(ExternalShipment.id == challenge.external_shipment_id)
        .with_for_update()
    )
    if shipment is None:
        await db.commit()
        return False
    pending_request = await db.scalar(
        select(DataSubjectRequest.id).where(
            DataSubjectRequest.external_shipment_id == challenge.external_shipment_id,
            DataSubjectRequest.status == "PENDING",
        )
    )
    if pending_request is None:
        request = DataSubjectRequest(
            external_shipment_id=challenge.external_shipment_id,
            status="PENDING",
            verified_at=now,
        )
        db.add(request)
        await db.flush()
        await log_audit(
            db,
            user_id=None,
            action="EXTERNAL_SHIPMENT_ERASURE_REQUESTED",
            entity_type="DataSubjectRequest",
            entity_id=str(request.id),
            metadata={"verification": "contact_code"},
        )
    await db.execute(
        update(ExternalShipmentErasureChallenge)
        .where(
            ExternalShipmentErasureChallenge.external_shipment_id == challenge.external_shipment_id,
            ExternalShipmentErasureChallenge.id != challenge.id,
            ExternalShipmentErasureChallenge.used_at.is_(None),
        )
        .values(used_at=now)
    )
    await db.commit()
    return True


async def list_erasure_requests(db: AsyncSession) -> list[DataSubjectRequest]:
    return list(
        (
            await db.execute(
                select(DataSubjectRequest)
                .options(
                    selectinload(DataSubjectRequest.user),
                    selectinload(DataSubjectRequest.external_shipment),
                )
                .order_by(DataSubjectRequest.requested_at.asc())
            )
        )
        .scalars()
        .all()
    )


def _redact_personal_values(value):  # type: ignore[no-untyped-def]
    if isinstance(value, dict):
        sensitive = ("phone", "email", "address", "name", "customer", "contact", "supplierreference")
        return {
            key: "[redacted]" if any(field in key.lower().replace("_", "") for field in sensitive)
            else _redact_personal_values(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_personal_values(item) for item in value]
    return value


async def _fulfill_account_erasure(db: AsyncSession, user: User) -> list[str]:
    media_public_ids: list[str] = []
    orders = list((await db.execute(select(Order).where(Order.user_id == user.id))).scalars().all())
    for order in orders:
        address = dict(order.shipping_address or {})
        for field in ("full_name", "email", "phone", "line1", "line2", "city", "postal_code"):
            address.pop(field, None)
        address["address_redacted"] = True
        order.shipping_address = address
        payments = list((await db.execute(select(Payment).where(Payment.order_id == order.id))).scalars().all())
        for payment in payments:
            if payment.raw_callback_payload is not None:
                payment.raw_callback_payload = {"personal_data_redacted": True}
            payment.proof_of_payment_url = None
        packages = list((await db.execute(select(Package).where(Package.order_id == order.id))).scalars().all())
        for package in packages:
            media_public_ids.extend(package.photo_public_ids or [])
            package.photo_urls = []
            package.photo_public_ids = []

    reviews = list((await db.execute(select(Review).where(Review.user_id == user.id))).scalars().all())
    for review in reviews:
        review.body = "[Review text removed at account holder request]"
        review.status = ReviewStatus.REJECTED

    threads = list((await db.execute(select(ChatThread).where(ChatThread.customer_id == user.id))).scalars().all())
    thread_ids = [thread.id for thread in threads]
    for thread in threads:
        thread.subject = "[Subject removed at account holder request]"
        thread.customer_id = None

    messages = list(
        (
            await db.execute(
                select(ChatMessage)
                .join(ChatThread, ChatThread.id == ChatMessage.thread_id)
                .where((ChatMessage.sender_id == user.id) | (ChatMessage.thread_id.in_(thread_ids) if thread_ids else False))
            )
        )
        .scalars()
        .all()
    )
    for message in messages:
        message.original_text = "[Message removed at account holder request]"
        message.translations_json = {}
        message.attachment_url = None
        message.sender_alias = "Deleted account"

    await db.execute(delete(Address).where(Address.user_id == user.id))
    audit_rows = list((await db.execute(select(AuditLog).where(AuditLog.user_id == user.id))).scalars().all())
    for audit in audit_rows:
        if audit.metadata_json is not None:
            audit.metadata_json = _redact_personal_values(audit.metadata_json)
    user.email = f"deleted-{user.id.hex}@privacy.invalid"
    user.name = "Deleted account"
    user.phone = None
    user.password_hash = hash_password(secrets.token_urlsafe(48))
    user.is_active = False
    user.mfa_secret_encrypted = None
    user.mfa_enabled = False
    user.mfa_last_counter = 0
    user.mfa_recovery_code_hashes = []
    user.session_version += 1
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    return media_public_ids


async def _fulfill_external_shipment_erasure(
    db: AsyncSession,
    shipment: ExternalShipment,
) -> list[str]:
    shipment = await db.scalar(
        select(ExternalShipment)
        .where(ExternalShipment.id == shipment.id)
        .options(selectinload(ExternalShipment.packages))
        .with_for_update()
    )
    if shipment is None:
        raise PrivacyRequestError("The shipment for this privacy request no longer exists.")
    if shipment.status != ExternalShipmentStatus.CANCELLED and any(
        package.status != PackageStatus.DELIVERED for package in shipment.packages
    ):
        raise PrivacyRequestError(
            "The parcel is still in progress. Retain and restrict the required details, then review again after delivery or cancellation."
        )

    personal_values = [shipment.customer_name, shipment.customer_phone, shipment.customer_email]
    shipment.privacy_restricted = True
    shipment.customer_name = "[redacted]"
    shipment.customer_phone = "[redacted]"
    shipment.customer_email = None
    shipment.supplier_reference = None
    shipment.notes = None

    package_ids = [package.id for package in shipment.packages]
    media_public_ids: list[str] = []
    for package in shipment.packages:
        media_public_ids.extend(package.photo_public_ids or [])
        package.photo_urls = []
        package.photo_public_ids = []
        package.notes = None
        package.qc_checklist_json = None

    event_filter = TrackingEvent.external_shipment_id == shipment.id
    if package_ids:
        event_filter = or_(event_filter, TrackingEvent.package_id.in_(package_ids))
    events = list((await db.execute(select(TrackingEvent).where(event_filter))).scalars().all())
    for event in events:
        event.note = None
        event.location = None
        # Labels carry the useful milestone; remove exact recorded identifiers if one was pasted into a label.
        for value in personal_values:
            if value:
                event.label = re.sub(re.escape(value), "[redacted]", event.label, flags=re.IGNORECASE)

    exception_filters = [
        (OpsException.entity_type == "ExternalShipment") & (OpsException.entity_id == str(shipment.id))
    ]
    if package_ids:
        exception_filters.append(
            (OpsException.entity_type == "Package") & OpsException.entity_id.in_([str(item) for item in package_ids])
        )
    exceptions = list((await db.execute(select(OpsException).where(or_(*exception_filters)))).scalars().all())
    for exception in exceptions:
        exception.description = "[Details redacted at data subject request]"
        exception.resolution = None

    if package_ids:
        declarations = list(
            (await db.execute(select(CustomsDeclaration).where(CustomsDeclaration.package_id.in_(package_ids))))
            .scalars()
            .all()
        )
        for declaration in declarations:
            declaration.notes = None

    audit_rows = list(
        (
            await db.execute(
                select(AuditLog).where(
                    or_(
                        (AuditLog.entity_type == "ExternalShipment") & (AuditLog.entity_id == str(shipment.id)),
                        (AuditLog.entity_type == "Package")
                        & AuditLog.entity_id.in_([str(item) for item in package_ids]),
                    )
                )
            )
        ).scalars().all()
    ) if package_ids else list(
        (await db.execute(select(AuditLog).where(
            (AuditLog.entity_type == "ExternalShipment") & (AuditLog.entity_id == str(shipment.id))
        ))).scalars().all()
    )
    for audit in audit_rows:
        audit.metadata_json = {"details_redacted": True}
    return media_public_ids


async def resolve_erasure_request(
    db: AsyncSession,
    *,
    request_id: uuid.UUID,
    decision: str,
    resolution_note: str,
    actor_user_id: uuid.UUID,
    review_again_at: datetime | None = None,
) -> DataSubjectRequest:
    request = await db.scalar(
        select(DataSubjectRequest)
        .where(DataSubjectRequest.id == request_id)
        .options(selectinload(DataSubjectRequest.user), selectinload(DataSubjectRequest.external_shipment))
        .with_for_update()
    )
    if request is None:
        raise PrivacyRequestError("Privacy request not found.")
    review_is_due = (
        request.status == "RETAINED"
        and request.review_again_at is not None
        and request.review_again_at <= datetime.now(UTC)
    )
    if request.status != "PENDING" and not review_is_due:
        raise PrivacyRequestError("This privacy request has already been reviewed.")
    if decision == "retain" and review_again_at is None:
        raise PrivacyRequestError("A review date is required when retaining personal data.")
    if decision == "retain" and review_again_at and review_again_at <= datetime.now(UTC):
        raise PrivacyRequestError("The follow-up review date must be in the future.")

    media_public_ids: list[str] = []
    if decision == "fulfill":
        if request.user_id is not None:
            user = await db.get(User, request.user_id)
            if user is None:
                raise PrivacyRequestError("The account for this privacy request no longer exists.")
            media_public_ids = await _fulfill_account_erasure(db, user)
            action = "ACCOUNT_ERASURE_FULFILLED"
        elif request.external_shipment is not None:
            media_public_ids = await _fulfill_external_shipment_erasure(db, request.external_shipment)
            request.processor_cleanup_pending = True
            action = "EXTERNAL_SHIPMENT_ERASURE_FULFILLED"
        else:
            raise PrivacyRequestError("This privacy request has no valid subject.")
        request.status = "FULFILLED"
        request.review_again_at = None
        request.media_cleanup_pending = bool(media_public_ids)
        request.media_cleanup_asset_ids = media_public_ids
    elif decision == "retain":
        request.status = "RETAINED"
        request.review_again_at = review_again_at
        if request.external_shipment is not None:
            request.external_shipment.privacy_restricted = True
        action = "ACCOUNT_ERASURE_RETAINED" if request.user_id is not None else "EXTERNAL_SHIPMENT_ERASURE_RETAINED"
    else:
        raise PrivacyRequestError("Unsupported review decision.")

    request.reviewed_at = datetime.now(UTC)
    request.reviewed_by_id = actor_user_id
    request.resolution_note = resolution_note.strip()
    await log_audit(
        db,
        user_id=actor_user_id,
        action=action,
        entity_type="DataSubjectRequest",
        entity_id=str(request.id),
        metadata={"decision": decision, "subjectType": "account" if request.user_id else "external_shipment"},
    )
    await db.commit()

    if media_public_ids:
        failed_public_ids: list[str] = []
        for public_id in media_public_ids:
            try:
                delete_image(public_id)
            except Exception:
                failed_public_ids.append(public_id)
                log.exception("Could not remove package media for a fulfilled privacy request.")
        request.media_cleanup_asset_ids = failed_public_ids
        request.media_cleanup_pending = bool(failed_public_ids)
        await db.commit()

    await db.refresh(request)
    return request


async def retry_media_cleanup(
    db: AsyncSession,
    *,
    request_id: uuid.UUID,
    actor_user_id: uuid.UUID,
) -> DataSubjectRequest:
    request = await db.scalar(
        select(DataSubjectRequest).where(DataSubjectRequest.id == request_id).with_for_update()
    )
    if request is None:
        raise PrivacyRequestError("Privacy request not found.")
    if request.status != "FULFILLED" or not request.media_cleanup_pending:
        raise PrivacyRequestError("There are no failed media deletions to retry.")
    failed_public_ids: list[str] = []
    attempted = list(request.media_cleanup_asset_ids or [])
    for public_id in attempted:
        try:
            delete_image(public_id)
        except Exception:
            failed_public_ids.append(public_id)
            log.exception("Could not retry package media deletion for a fulfilled privacy request.")
    request.media_cleanup_asset_ids = failed_public_ids
    request.media_cleanup_pending = bool(failed_public_ids)
    await log_audit(
        db,
        user_id=actor_user_id,
        action="PRIVACY_MEDIA_CLEANUP_RETRIED",
        entity_type="DataSubjectRequest",
        entity_id=str(request.id),
        metadata={"attemptedCount": len(attempted), "remainingCount": len(failed_public_ids)},
    )
    await db.commit()
    await db.refresh(request)
    return request


async def complete_processor_cleanup(
    db: AsyncSession,
    *,
    request_id: uuid.UUID,
    actor_user_id: uuid.UUID,
    note: str,
) -> DataSubjectRequest:
    request = await db.scalar(
        select(DataSubjectRequest).where(DataSubjectRequest.id == request_id).with_for_update()
    )
    if request is None:
        raise PrivacyRequestError("Privacy request not found.")
    if request.external_shipment_id is None or request.status != "FULFILLED":
        raise PrivacyRequestError("Processor cleanup applies only to fulfilled external-shipment requests.")
    if not request.processor_cleanup_pending:
        raise PrivacyRequestError("External processor follow-up is already marked complete.")
    request.processor_cleanup_pending = False
    await log_audit(
        db,
        user_id=actor_user_id,
        action="EXTERNAL_SHIPMENT_PROCESSOR_CLEANUP_CONFIRMED",
        entity_type="DataSubjectRequest",
        entity_id=str(request.id),
        metadata={"note": note.strip()},
    )
    await db.commit()
    await db.refresh(request)
    return request
