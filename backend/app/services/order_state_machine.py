import uuid
from decimal import Decimal

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.enums import (
    OrderStatus,
    PackageStatus,
    PaymentStatus,
    StockType,
    SupplierOrderStatus,
)
from app.models.orders import Order, OrderItem, OrderStatusHistory
from app.models.payments import SupplierOrder
from app.models.pricing import DiscountCode
from app.services.audit import log_audit
from app.services.notifications.whatsapp import (
    customer_order_status_whatsapp_message,
    send_whatsapp,
)
from app.worker.pool import enqueue_notify_supplier_new_order

# Canonical backend status flow. The client-facing stepper and the internal
# supplier timeline (see mockups) are presentation-layer groupings of this
# single enum, not separate status fields.
TRANSITIONS: dict[OrderStatus, list[OrderStatus]] = {
    OrderStatus.PENDING_PAYMENT: [OrderStatus.PAID, OrderStatus.CANCELLED],
    OrderStatus.PAID: [OrderStatus.SENT_TO_SUPPLIER, OrderStatus.CANCELLED],
    OrderStatus.SENT_TO_SUPPLIER: [OrderStatus.SUPPLIER_PROCESSING, OrderStatus.CANCELLED],
    OrderStatus.SUPPLIER_PROCESSING: [OrderStatus.READY_FOR_PICKUP, OrderStatus.CANCELLED],
    OrderStatus.READY_FOR_PICKUP: [OrderStatus.RECEIVED_AT_OFFICE],
    OrderStatus.RECEIVED_AT_OFFICE: [OrderStatus.SHIPPED_INTERNATIONALLY],
    OrderStatus.SHIPPED_INTERNATIONALLY: [OrderStatus.IN_TRANSIT],
    OrderStatus.IN_TRANSIT: [OrderStatus.DELIVERED],
    OrderStatus.DELIVERED: [],
    OrderStatus.CANCELLED: [],
}

# Groupings used to render the client-facing stepper from the mockup
# (Order Received -> Payment Confirmed -> Processing -> In Warehouse -> Shipping -> Out for Delivery).
CLIENT_STEPPER_GROUPS: list[dict] = [
    {"label": "Order Received", "statuses": [OrderStatus.PENDING_PAYMENT]},
    {"label": "Payment Confirmed", "statuses": [OrderStatus.PAID]},
    {
        "label": "Processing",
        "statuses": [OrderStatus.SENT_TO_SUPPLIER, OrderStatus.SUPPLIER_PROCESSING, OrderStatus.READY_FOR_PICKUP],
    },
    {"label": "In Warehouse", "statuses": [OrderStatus.RECEIVED_AT_OFFICE]},
    {"label": "Shipping", "statuses": [OrderStatus.SHIPPED_INTERNATIONALLY]},
    {"label": "Out for Delivery", "statuses": [OrderStatus.IN_TRANSIT, OrderStatus.DELIVERED]},
]

# Groupings used to render the internal supplier timeline from the admin mockup
# (Order Created -> Sent to Supplier -> In Production -> Pending Quality Check -> Ready for Dispatch).
SUPPLIER_TIMELINE_GROUPS: list[dict] = [
    {"label": "Order Created", "statuses": [OrderStatus.PENDING_PAYMENT, OrderStatus.PAID]},
    {"label": "Sent to Supplier", "statuses": [OrderStatus.SENT_TO_SUPPLIER]},
    {"label": "In Production", "statuses": [OrderStatus.SUPPLIER_PROCESSING]},
    {"label": "Pending Quality Check", "statuses": [OrderStatus.READY_FOR_PICKUP]},
    {"label": "Ready for Dispatch", "statuses": [OrderStatus.RECEIVED_AT_OFFICE]},
]


class InvalidTransitionError(Exception):
    pass


class OrderNotFoundError(Exception):
    pass


def can_transition(from_status: OrderStatus, to_status: OrderStatus) -> bool:
    return to_status in TRANSITIONS.get(from_status, [])


def assert_valid_transition(from_status: OrderStatus, to_status: OrderStatus) -> None:
    if not can_transition(from_status, to_status):
        raise InvalidTransitionError(f"Invalid order status transition: {from_status} -> {to_status}")


async def transition_order_status(
    db: AsyncSession,
    order_id: uuid.UUID,
    to_status: OrderStatus,
    *,
    actor_user_id: uuid.UUID | None = None,
    note: str | None = None,
) -> Order:
    # populate_existing=True: this order may already be in the session's
    # identity map without these relationships loaded (e.g. a plain db.get()
    # earlier in the same request) - without it, db.get() silently skips
    # these options and later synchronous attribute access (order.supplier_orders,
    # item.product) falls back to lazy-loading, which isn't supported under
    # the async engine and raises MissingGreenlet.
    order = await db.get(
        Order,
        order_id,
        populate_existing=True,
        options=[
            selectinload(Order.items).selectinload(OrderItem.product),
            selectinload(Order.items).selectinload(OrderItem.variant),
            selectinload(Order.user),
            selectinload(Order.supplier_orders),
            selectinload(Order.payments),
        ],
    )
    if order is None:
        raise OrderNotFoundError(f"Order {order_id} not found")

    assert_valid_transition(order.status, to_status)
    from_status = order.status

    order.status = to_status
    db.add(OrderStatusHistory(order_id=order_id, from_status=from_status, to_status=to_status, changed_by_id=actor_user_id, note=note))

    new_supplier_order_ids: list[uuid.UUID] = []
    if to_status == OrderStatus.SENT_TO_SUPPLIER:
        supplier_ids = sorted({item.product.supplier_id for item in order.items}, key=str)
        for idx, supplier_id in enumerate(supplier_ids, start=1):
            existing = next((so for so in order.supplier_orders if so.supplier_id == supplier_id), None)
            if existing is None:
                sub_order_number = f"{order.order_number}-{idx:03d}"
                new_supplier_order = SupplierOrder(
                    order_id=order_id,
                    supplier_id=supplier_id,
                    status=SupplierOrderStatus.SENT,
                    sub_order_number=sub_order_number,
                )
                db.add(new_supplier_order)
                await db.flush()
                new_supplier_order_ids.append(new_supplier_order.id)
    elif to_status == OrderStatus.CANCELLED:
        has_paid = any(p.status == PaymentStatus.SUCCESS for p in order.payments) or from_status != OrderStatus.PENDING_PAYMENT
        if not has_paid:
            order.cancellation_fee_usd = Decimal("0.00")
            order.refund_amount_usd = Decimal("0.00")
        elif from_status == OrderStatus.SUPPLIER_PROCESSING:
            fee = (order.total_amount_usd * Decimal("0.20")).quantize(Decimal("0.01"))
            order.cancellation_fee_usd = fee
            order.refund_amount_usd = (order.total_amount_usd - fee).quantize(Decimal("0.01"))
        else:
            order.cancellation_fee_usd = Decimal("0.00")
            order.refund_amount_usd = order.total_amount_usd

        # Inventory restocking (only when stock was actually reserved/decremented)
        for item in order.items:
            if (
                item.variant is not None
                and item.product is not None
                and item.product.stock_type == StockType.READY_TO_SHIP
            ):
                item.variant.stock_qty += item.quantity

        # Release discount code usage if cancelled prior to payment
        if from_status == OrderStatus.PENDING_PAYMENT and order.discount_code_id is not None:
            await db.execute(
                update(DiscountCode)
                .where(DiscountCode.id == order.discount_code_id, DiscountCode.times_used > 0)
                .values(times_used=DiscountCode.times_used - 1)
            )

        # Decline active supplier orders
        for so in order.supplier_orders:
            if so.status != SupplierOrderStatus.DECLINED:
                so.status = SupplierOrderStatus.DECLINED
                so.decline_reason = note or "Order cancelled"

    customer_phone = None
    if isinstance(order.shipping_address, dict):
        customer_phone = order.shipping_address.get("phone")
    if not customer_phone and order.user:
        customer_phone = order.user.phone
    order_lang = order.user.preferred_locale if order.user else "en"
    order_num = order.order_number
    order_trk = order.tracking_number

    await log_audit(
        db,
        user_id=actor_user_id,
        action="TRANSITION_ORDER_STATUS",
        entity_type="Order",
        entity_id=str(order_id),
        metadata={"from": from_status.value, "to": to_status.value, "note": note},
    )
    await db.commit()

    for supplier_order_id in new_supplier_order_ids:
        await enqueue_notify_supplier_new_order(str(supplier_order_id))

    if customer_phone:
        await send_whatsapp(
            customer_phone,
            customer_order_status_whatsapp_message(
                order_number=order_num,
                status=to_status.value,
                tracking_number=order_trk,
                lang=order_lang,
            ),
        )

    return order


async def sync_order_status_from_supplier_orders(db: AsyncSession, order_id: uuid.UUID) -> None:
    """Reconciles Order.status with the aggregate state of its SupplierOrders."""
    order = await db.get(Order, order_id, populate_existing=True, options=[selectinload(Order.supplier_orders)])
    if order is None or not order.supplier_orders:
        return

    declined = [so for so in order.supplier_orders if so.status == SupplierOrderStatus.DECLINED]
    if declined:
        await log_audit(
            db,
            user_id=None,
            action="SUPPLIER_ORDER_DECLINED_FLAG",
            entity_type="Order",
            entity_id=str(order_id),
            metadata={
                "reason": "One or more suppliers declined their portion - admin must resolve manually",
                "declinedSupplierOrderIds": [str(so.id) for so in declined],
            },
        )
        await db.commit()
        return

    any_working = any(
        so.status in (SupplierOrderStatus.ACKNOWLEDGED, SupplierOrderStatus.IN_PRODUCTION, SupplierOrderStatus.READY)
        for so in order.supplier_orders
    )
    if any_working and order.status == OrderStatus.SENT_TO_SUPPLIER:
        await transition_order_status(
            db,
            order_id,
            OrderStatus.SUPPLIER_PROCESSING,
            note="Auto-advanced: supplier acknowledged or started production",
        )
        order = await db.get(Order, order_id, populate_existing=True, options=[selectinload(Order.supplier_orders)])
        if order is None:
            return

    all_ready = all(so.status == SupplierOrderStatus.READY for so in order.supplier_orders)
    if all_ready and order.status == OrderStatus.SUPPLIER_PROCESSING:
        await transition_order_status(
            db,
            order_id,
            OrderStatus.READY_FOR_PICKUP,
            note="Auto-advanced: all suppliers marked their portion ready",
        )


_LOGISTICS_MILESTONE_ORDER: list[OrderStatus] = [
    OrderStatus.PAID,
    OrderStatus.SENT_TO_SUPPLIER,
    OrderStatus.SUPPLIER_PROCESSING,
    OrderStatus.READY_FOR_PICKUP,
    OrderStatus.RECEIVED_AT_OFFICE,
    OrderStatus.SHIPPED_INTERNATIONALLY,
    OrderStatus.IN_TRANSIT,
    OrderStatus.DELIVERED,
]


async def sync_order_status_from_packages(
    db: AsyncSession, order_id: uuid.UUID, *, actor_user_id: uuid.UUID | None = None
) -> None:
    """Keeps commercial Order.status aligned with physical Package progress once paid."""
    order = await db.get(
        Order,
        order_id,
        populate_existing=True,
        options=[selectinload(Order.packages), selectinload(Order.supplier_orders)],
    )
    if order is None or order.status in (OrderStatus.PENDING_PAYMENT, OrderStatus.CANCELLED, OrderStatus.DELIVERED):
        return
    if order.status not in _LOGISTICS_MILESTONE_ORDER:
        return
    if not order.packages:
        return
    # Wait until every split supplier has at least a package row if split supplier orders exist
    if order.supplier_orders and len(order.packages) < len(order.supplier_orders):
        return
    # Do not advance order automatically while any package sits in EXCEPTION or EXPECTED
    active_pkgs = [p for p in order.packages]
    if any(p.status in (PackageStatus.EXCEPTION, PackageStatus.EXPECTED) for p in active_pkgs):
        return

    status_rank = {
        PackageStatus.RECEIVED: 0,
        PackageStatus.READY_FOR_CONSOLIDATION: 0,
        PackageStatus.CONSOLIDATED: 0,
        PackageStatus.IN_TRANSIT: 1,
        PackageStatus.AT_CUSTOMS_KENYA: 2,
        PackageStatus.AT_TRANSIT_HUB: 1,
        PackageStatus.AWAITING_CUSTOMS: 2,
        PackageStatus.READY_FOR_DELIVERY: 2,
        PackageStatus.DELIVERED: 3,
    }
    min_rank = min(status_rank.get(p.status, 0) for p in active_pkgs)
    target_by_rank = {
        0: OrderStatus.RECEIVED_AT_OFFICE,
        1: OrderStatus.SHIPPED_INTERNATIONALLY,
        2: OrderStatus.IN_TRANSIT,
        3: OrderStatus.DELIVERED,
    }
    target_status = target_by_rank[min_rank]
    current_idx = _LOGISTICS_MILESTONE_ORDER.index(order.status)
    target_idx = _LOGISTICS_MILESTONE_ORDER.index(target_status)

    while current_idx < target_idx:
        next_status = _LOGISTICS_MILESTONE_ORDER[current_idx + 1]
        await transition_order_status(
            db,
            order_id,
            next_status,
            actor_user_id=actor_user_id,
            note=f"Auto-synced from warehouse package stage ({target_status.value})",
        )
        current_idx += 1
