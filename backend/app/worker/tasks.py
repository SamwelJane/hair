import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.db.session import async_session_factory
from app.models.enums import OrderStatus, PaymentProviderType
from app.models.identity import User
from app.models.orders import Order, OrderItem
from app.models.payments import SupplierOrder
from app.models.privacy import ExternalShipmentErasureChallenge
from app.services import order_state_machine
from app.services.notifications.email import (
    send_email,
    supplier_order_email,
    supplier_order_status_change_email,
)
from app.services.notifications.whatsapp import send_whatsapp, supplier_order_whatsapp_message

logger = logging.getLogger(__name__)
settings = get_settings()


async def notify_supplier_new_order(ctx: dict[str, Any], supplier_order_id: str) -> None:
    """Port of the old app's queue/jobs/notify-supplier.ts processOne() for
    NEW_ORDER jobs. Runs in the arq worker process, on its own DB session."""
    async with async_session_factory() as db:
        supplier_order = await db.get(
            SupplierOrder,
            supplier_order_id,
            options=[selectinload(SupplierOrder.supplier), selectinload(SupplierOrder.order)],
        )
        if supplier_order is None:
            logger.warning("notify_supplier_new_order: SupplierOrder %s not found", supplier_order_id)
            return

        items = (
            (
                await db.execute(
                    select(OrderItem)
                    .join(OrderItem.product)
                    .where(
                        OrderItem.order_id == supplier_order.order_id,
                        OrderItem.product.has(supplier_id=supplier_order.supplier_id),
                    )
                    .options(selectinload(OrderItem.product), selectinload(OrderItem.variant))
                )
            )
            .scalars()
            .all()
        )

        display_order_number = supplier_order.sub_order_number or supplier_order.order.order_number

        def _format_item_line(item: OrderItem) -> str:
            specs: list[str] = []
            if item.variant:
                specs.extend([p for p in (item.variant.length, item.variant.density, item.variant.color, item.variant.texture) if p])
            if item.product.lace_size:
                specs.append(f"Lace {item.product.lace_size.value}")
            if item.product.drawn_type:
                specs.append(item.product.drawn_type.value.replace("_", " ").title())
            spec_str = f" ({', '.join(specs)})" if specs else ""
            return f"{item.quantity}x {item.product.name}{spec_str}"

        product_lines = [_format_item_line(item) for item in items]
        product_lines.append(f"Drop-off Tracking Slip: {supplier_order.order.tracking_number} -> Cherubim VN Warehouse")

        supplier_user = (
            await db.get(User, supplier_order.supplier.user_id)
            if supplier_order.supplier.user_id is not None
            else None
        )
        supplier_lang = supplier_user.preferred_locale if supplier_user else "vi"

        subject, html = supplier_order_email(
            supplier_name=supplier_order.supplier.name,
            order_number=display_order_number,
            product_lines=product_lines,
            lang=supplier_lang,
        )
        await send_email(supplier_order.supplier.email, subject, html)

        await send_whatsapp(
            supplier_order.supplier.whatsapp_number,
            supplier_order_whatsapp_message(
                supplier_name=supplier_order.supplier.name,
                order_number=display_order_number,
                product_lines=product_lines,
                lang=supplier_lang,
            ),
        )


async def notify_supplier_status_change(ctx: dict[str, Any], supplier_order_id: str, to_status: str) -> None:
    """Internal ops notification whenever a supplier updates their portion of
    an order - fires on every SupplierOrder status change past the initial
    send. Skipped entirely if ADMIN_NOTIFICATION_EMAIL isn't configured."""
    if not settings.admin_notification_email:
        logger.warning("ADMIN_NOTIFICATION_EMAIL not set - skipping status-change notification")
        return

    async with async_session_factory() as db:
        supplier_order = await db.get(
            SupplierOrder,
            supplier_order_id,
            options=[selectinload(SupplierOrder.supplier), selectinload(SupplierOrder.order)],
        )
        if supplier_order is None:
            logger.warning("notify_supplier_status_change: SupplierOrder %s not found", supplier_order_id)
            return

        subject, html = supplier_order_status_change_email(
            supplier_name=supplier_order.supplier.name,
            order_number=supplier_order.order.order_number,
            status=to_status,
            eta_days=supplier_order.eta_days,
            decline_reason=supplier_order.decline_reason,
        )
        await send_email(settings.admin_notification_email, subject, html)


async def expire_unpaid_orders(ctx: dict[str, Any]) -> int:
    """Auto-cancels stale PENDING_PAYMENT orders (24h for M-Pesa, 48h for bank
    transfer) so reserved READY_TO_SHIP stock and limited discount codes are released."""
    now = datetime.now(UTC)
    mpesa_cutoff = now - timedelta(hours=24)
    bank_cutoff = now - timedelta(hours=48)
    cancelled_count = 0

    async with async_session_factory() as db:
        orders = (
            (
                await db.execute(
                    select(Order)
                    .where(Order.status == OrderStatus.PENDING_PAYMENT)
                    .options(selectinload(Order.payments))
                )
            )
            .scalars()
            .all()
        )
        for order in orders:
            is_bank_only = bool(order.payments) and all(
                p.provider == PaymentProviderType.BANK_TRANSFER for p in order.payments
            )
            cutoff = bank_cutoff if is_bank_only else mpesa_cutoff
            if order.created_at <= cutoff:
                await order_state_machine.transition_order_status(
                    db,
                    order.id,
                    OrderStatus.CANCELLED,
                    note="Auto-cancelled after payment window expired",
                )
                cancelled_count += 1
    return cancelled_count


async def expire_external_erasure_challenges(ctx: dict[str, Any]) -> int:
    """Remove used and expired verification codes without retaining challenge history."""
    now = datetime.now(UTC)
    async with async_session_factory() as db:
        result = await db.execute(
            delete(ExternalShipmentErasureChallenge).where(
                or_(
                    ExternalShipmentErasureChallenge.used_at.is_not(None),
                    ExternalShipmentErasureChallenge.expires_at <= now,
                )
            )
        )
        await db.commit()
        return result.rowcount or 0
