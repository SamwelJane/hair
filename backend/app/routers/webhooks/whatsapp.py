"""Meta WhatsApp Business Cloud API webhook handler.

Registers two endpoints at /webhooks/whatsapp:

GET  /webhooks/whatsapp  — Hub verification handshake (Meta requires this on
                           webhook registration). Validates the hub.verify_token
                           and echoes back hub.challenge.

POST /webhooks/whatsapp  — Inbound message handler. Parses incoming WhatsApp
                           messages and runs a simple two-way interactive bot:

  Customer sends:  → any text containing an order number (e.g. ORD-20250918-00123)
  Bot replies:     → live order status + next step description

  Customer sends "HELP" or unrecognised text → usage instructions.

Meta webhook payload reference:
  https://developers.facebook.com/docs/whatsapp/cloud-api/webhooks/payload-examples
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import re

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.deps import get_db
from app.integrations.meta_whatsapp import normalize_phone_e164, send_text_message
from app.models.external_shipments import ExternalShipment
from app.models.orders import Order
from app.models.packages import Package
from app.services.order_state_machine import CLIENT_STEPPER_GROUPS

log = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks/whatsapp", tags=["webhooks"])

_ORDER_NUMBER_RE = re.compile(r"\bORD-\d{8}-[A-Z0-9]{5,6}\b", re.IGNORECASE)
_TRACKING_NUMBER_RE = re.compile(r"\bVNKE-(?:EXT-)?\d{8}-[A-Z0-9]{6}\b", re.IGNORECASE)

_STATUS_DESCRIPTIONS: dict[str, str] = {
    "PENDING_PAYMENT":        "Waiting for your payment confirmation.",
    "PAID":                   "Payment confirmed — we're preparing your order.",
    "SENT_TO_SUPPLIER":       "Order sent to the factory for production.",
    "SUPPLIER_PROCESSING":    "Your hair is being crafted — this can take 7–14 days.",
    "READY_FOR_PICKUP":       "Production complete. Being packed and dispatched from Vietnam.",
    "RECEIVED_AT_OFFICE":     "Arrived at our Vietnam office, ready for air freight.",
    "SHIPPED_INTERNATIONALLY":"Dispatched internationally — on its way to Kenya.",
    "IN_TRANSIT":             "Clearing customs in Kenya.",
    "DELIVERED":              "Delivered — thank you for choosing Hiar Business.",
    "CANCELLED":              "Order cancelled. Contact us if this was a mistake.",
}


# ── GET — Hub Verification ────────────────────────────────────────────────────

@router.get("")
async def verify_webhook(
    hub_mode: str | None = Query(default=None, alias="hub.mode"),
    hub_verify_token: str | None = Query(default=None, alias="hub.verify_token"),
    hub_challenge: str | None = Query(default=None, alias="hub.challenge"),
) -> Response:
    settings = get_settings()
    if hub_mode == "subscribe" and hub_verify_token == settings.meta_whatsapp_verify_token:
        return Response(content=hub_challenge or "", media_type="text/plain")
    raise HTTPException(status_code=403, detail="Verification token mismatch")


def _verify_meta_signature(raw_body: bytes, signature_header: str | None, app_secret: str) -> bool:
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature_header.removeprefix("sha256="))


# ── POST — Inbound Message Bot ────────────────────────────────────────────────

@router.post("")
async def receive_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Process inbound messages from Meta. Verifies X-Hub-Signature-256 when
    META_WHATSAPP_APP_SECRET is configured (mandatory in production)."""
    settings = get_settings()
    raw_body = await request.body()
    if settings.meta_whatsapp_app_secret:
        if not _verify_meta_signature(raw_body, request.headers.get("x-hub-signature-256"), settings.meta_whatsapp_app_secret):
            raise HTTPException(status_code=403, detail="Invalid webhook signature")
    elif settings.app_env == "production":
        raise HTTPException(status_code=503, detail="WhatsApp app secret not configured")

    try:
        payload = json.loads(raw_body)
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError):
        # Malformed body — still 200 so Meta doesn't keep retrying
        return {"status": "ignored"}

    log.debug("meta_whatsapp.webhook_received")

    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for message in value.get("messages", []):
                sender = message.get("from")  # E.164 phone number
                msg_type = message.get("type")

                if msg_type != "text":
                    # Ignore non-text (images, stickers, reactions, etc.)
                    continue

                body: str = message.get("text", {}).get("body", "").strip()
                if not body or not sender:
                    continue

                await _handle_inbound_text(db=db, sender=sender, body=body)

    return {"status": "ok"}


async def _handle_inbound_text(*, db: AsyncSession, sender: str, body: str) -> None:
    """Parse inbound text and reply with live order status or help text."""
    upper = body.upper()

    tracking_matches = _TRACKING_NUMBER_RE.findall(body)
    order_matches = _ORDER_NUMBER_RE.findall(body)
    if tracking_matches:
        reply = await _build_tracking_reply(db, tracking_matches[0].upper())
    elif order_matches:
        order_number = order_matches[0].upper()
        reply = await _build_status_reply(db, order_number, sender=sender)
    elif upper in ("HELP", "HI", "HELLO", "STATUS"):
        reply = (
            "*Hi! Welcome to Hiar Business.*\n\n"
            "To check your order status, send your order number "
            "(e.g. *ORD-20250918-00123*) or tracking number (*VNKE-...*).\n\n"
            "You can find these in your confirmation page or WhatsApp updates."
        )
    else:
        reply = (
            "*Hiar Business Support*\n\n"
            "To track your order, please reply with your order number "
            "(e.g. *ORD-20250918-00123*) or tracking number (*VNKE-...*).\n\n"
            "If you need further assistance, call us at +254 700 000 000."
        )

    try:
        await send_text_message(sender, reply)
    except (httpx.HTTPError, RuntimeError, ValueError, OSError) as exc:
        log.warning("meta_whatsapp.bot_reply_failed sender=%s error=%s", sender, exc)


async def _build_tracking_reply(db: AsyncSession, tracking_number: str) -> str:
    order = await db.scalar(select(Order).where(Order.tracking_number == tracking_number))
    external = None
    if order is None:
        external = await db.scalar(select(ExternalShipment).where(ExternalShipment.tracking_number == tracking_number))
    if order is None and external is None:
        return f"[NOT FOUND] Tracking number *{tracking_number}* was not found."

    if order is not None:
        pkgs = (await db.execute(select(Package).where(Package.order_id == order.id))).scalars().all()
        status_label = (pkgs[0].status.value if pkgs else order.status.value).replace("_", " ").title()
    else:
        assert external is not None
        pkgs = (await db.execute(select(Package).where(Package.external_shipment_id == external.id))).scalars().all()
        status_label = (pkgs[0].status.value if pkgs else external.status.value).replace("_", " ").title()

    return (
        f"[TRACKING STATUS] {tracking_number}\n\n"
        f"Current Stage: *{status_label}*\n"
        f"Packages: {len(pkgs)}\n\n"
        f"Reply HELP for assistance."
    )


async def _build_status_reply(db: AsyncSession, order_number: str, *, sender: str) -> str:
    order = await db.scalar(
        select(Order).where(Order.order_number == order_number.upper()).options(selectinload(Order.user))
    )
    if order is None:
        return (
            f"[NOT FOUND] Order *{order_number}* was not found.\n\n"
            "Please check the order number and try again, or contact us "
            "at +254 700 000 000."
        )

    # Verify sender phone owns this order to prevent cross-customer enumeration
    sender_norm = normalize_phone_e164(sender)
    allowed_phones: set[str] = set()
    if isinstance(order.shipping_address, dict) and order.shipping_address.get("phone"):
        allowed_phones.add(normalize_phone_e164(str(order.shipping_address["phone"])))
    if order.user and order.user.phone:
        allowed_phones.add(normalize_phone_e164(order.user.phone))
    if allowed_phones and sender_norm not in allowed_phones:
        return (
            f"We could not verify this phone number for order *{order_number}*. "
            "Please message from the phone number used at checkout or use your tracking number."
        )

    status = order.status.value
    description = _STATUS_DESCRIPTIONS.get(status, status.replace("_", " ").title())

    # Determine progress step from CLIENT_STEPPER_GROUPS
    step_label = "Processing"
    for group in CLIENT_STEPPER_GROUPS:
        if order.status in group["statuses"]:
            step_label = group["label"]
            break

    tracking_line = f"\nTracking Number: `{order.tracking_number}`" if order.tracking_number else ""

    return (
        f"[ORDER STATUS] {order_number}\n\n"
        f"Stage: *{step_label}*\n"
        f"Status: *{status.replace('_', ' ').title()}*\n"
        f"{description}{tracking_line}\n\n"
        f"Reply HELP for assistance."
    )

