"""WhatsApp notification service — Meta WhatsApp Business Cloud API.

Replaces the former Twilio-based sender. All outbound messages route through
app.integrations.meta_whatsapp.send_text_message(), which gracefully no-ops
in dev/test when META_WHATSAPP_TOKEN is absent.

This module is the single canonical place for:
  1. Sending WhatsApp messages from backend services / workers.
  2. Defining all customer-facing message body templates.
"""

from __future__ import annotations

import logging

from app.integrations.meta_whatsapp import send_text_message

logger = logging.getLogger(__name__)


async def send_whatsapp(to: str, body: str) -> None:
    """Send a WhatsApp message via Meta Cloud API.

    Falls back to a log warning (no-op) when the integration is not
    configured — same behaviour the old Twilio version used so existing
    callers require no changes.
    """
    try:
        await send_text_message(to, body)
    except Exception as exc:  # noqa: BLE001
        # Never let a notification failure crash the request/job.
        logger.warning("WhatsApp send failed to %s: %s", to, exc)


def customer_order_status_whatsapp_message(
    *, order_number: str, status: str, tracking_number: str | None, lang: str = "en"
) -> str:
    status_label = status.replace("_", " ").title()
    if lang == "fr":
        tracking = f"\nSuivi : {tracking_number}" if tracking_number else ""
        return (
            f"[MISE À JOUR COMMANDE] Hiar Business\n\n"
            f"Votre commande *{order_number}* est maintenant : *{status_label}*{tracking}\n\n"
            f"Répondez avec votre numéro de commande à tout moment."
        )
    if lang == "vi":
        tracking = f"\nMã vận đơn: {tracking_number}" if tracking_number else ""
        return (
            f"[CẬP NHẬT ĐƠN HÀNG] Hiar Business\n\n"
            f"Đơn hàng *{order_number}* của bạn hiện ở trạng thái: *{status_label}*{tracking}\n\n"
            f"Nhắn lại mã đơn hàng bất cứ lúc nào để kiểm tra trực tiếp."
        )
    tracking = f"\nTracking: {tracking_number}" if tracking_number else ""
    return (
        f"[ORDER UPDATE] Hiar Business\n\n"
        f"Your order *{order_number}* is now: *{status_label}*{tracking}\n\n"
        f"Reply with your order number at any time for live status."
    )


def customer_package_received_whatsapp_message(
    *, order_number: str, tracking_number: str, country_name: str = "Kenya", lang: str = "en"
) -> str:
    if lang == "fr":
        return (
            f"[COLIS REÇU] Hiar Business\n\n"
            f"Votre colis pour la commande *{order_number}* est arrivé à notre entrepôt au Vietnam.\n"
            f"Suivi : {tracking_number}\n\n"
            f"Nous vous préviendrons dès son expédition vers {country_name}."
        )
    if lang == "vi":
        return (
            f"[ĐÃ NHẬN KIỆN HÀNG] Hiar Business\n\n"
            f"Kiện hàng cho đơn *{order_number}* đã đến kho Việt Nam và đang được kiểm tra.\n"
            f"Mã vận đơn: {tracking_number}\n\n"
            f"Chúng tôi sẽ thông báo ngay khi hàng xuất kho đi {country_name}."
        )
    return (
        f"[PACKAGE RECEIVED] Hiar Business\n\n"
        f"Your package for order *{order_number}* has arrived at our Vietnam warehouse "
        f"and is being processed.\n"
        f"Tracking: {tracking_number}\n\n"
        f"We will notify you when it is dispatched to {country_name}."
    )


def customer_customs_cleared_whatsapp_message(
    *,
    order_number: str,
    tracking_number: str,
    country_name: str = "Kenya",
    hub_name: str = "our Nairobi office",
    lang: str = "en",
) -> str:
    if lang == "fr":
        return (
            f"[PRÊT POUR RETRAIT] Hiar Business\n\n"
            f"La commande *{order_number}* a passé la douane ({country_name}) et est prête "
            f"à {hub_name}.\n"
            f"Suivi : {tracking_number}\n\n"
            f"Notre équipe locale vous contactera pour les détails de remise."
        )
    if lang == "vi":
        return (
            f"[SẴN SÀNG GIAO NHẬN] Hiar Business\n\n"
            f"Đơn hàng *{order_number}* đã thông quan tại {country_name} và sẵn sàng nhận tại {hub_name}.\n"
            f"Mã vận đơn: {tracking_number}"
        )
    return (
        f"[READY FOR PICKUP] Hiar Business\n\n"
        f"Order *{order_number}* has cleared customs in {country_name} and is ready for collection "
        f"at {hub_name}.\n"
        f"Tracking: {tracking_number}\n\n"
        f"Our team will be in touch with collection details."
    )


def customer_departed_vietnam_whatsapp_message(
    *, order_number: str, country_name: str = "Kenya", lang: str = "en"
) -> str:
    if lang == "fr":
        return (
            f"[COMMANDE EXPÉDIÉE] Hiar Business\n\n"
            f"Votre commande *{order_number}* a quitté notre entrepôt du Vietnam vers {country_name}. "
            f"Délai estimé : 5 à 7 jours ouvrables."
        )
    if lang == "vi":
        return (
            f"[ĐÃ XUẤT KHO VIỆT NAM] Hiar Business\n\n"
            f"Đơn hàng *{order_number}* đã rời kho Việt Nam đi {country_name}. Thời gian dự kiến: 5–7 ngày làm việc."
        )
    return (
        f"[ORDER DISPATCHED] Hiar Business\n\n"
        f"Your order *{order_number}* has left our Vietnam warehouse and is on its way "
        f"to {country_name}. Expected transit time: 5–7 business days.\n\n"
        f"We will update you once it clears customs."
    )


def supplier_order_whatsapp_message(
    *, supplier_name: str, order_number: str, product_lines: list[str], lang: str = "en"
) -> str:
    if lang == "vi":
        lines = [f"Xin chào {supplier_name}, có đơn hàng sản xuất mới: *{order_number}*."]
        lines.extend(f"• {line}" for line in product_lines)
        lines.append("\nVui lòng xác nhận đã nhận đơn và thời gian hoàn thành dự kiến.")
        return "\n".join(lines)
    if lang == "fr":
        lines = [f"Bonjour {supplier_name}, nouvelle commande à produire : *{order_number}*."]
        lines.extend(f"• {line}" for line in product_lines)
        lines.append("\nMerci de confirmer la réception et la date d'achèvement.")
        return "\n".join(lines)
    lines = [f"Hello {supplier_name}, new order to produce: *{order_number}*."]
    lines.extend(f"• {line}" for line in product_lines)
    lines.append("\nPlease confirm receipt and expected completion date.")
    return "\n".join(lines)
