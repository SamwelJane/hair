"""Idempotent local/demo seed for role logins and the VN-to-Africa commerce flow.

Usage (from backend):
    .venv/Scripts/python.exe -m scripts.seed_demo_data

This script writes only to a local development/test database and never calls
payment, email, WhatsApp, live FX, or other external service integrations.
"""

import asyncio
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any
from urllib.parse import urlsplit

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import async_session_factory
from app.models.catalog import Category, Product, ProductVariant, Supplier
from app.models.consolidation import Consolidation
from app.models.customs import CustomsDeclaration
from app.models.enums import (
    ConsolidationStatus,
    CustomsStatus,
    DiscountType,
    HairCategory,
    OrderStatus,
    PackageCondition,
    PackageQCStatus,
    PackageStatus,
    PaymentProviderType,
    PaymentStatus,
    ProductStatus,
    ReviewStatus,
    StockType,
    SupplierOrderStatus,
    UserRole,
    WarehouseType,
)
from app.models.identity import Address, User
from app.models.orders import Order, OrderItem, OrderStatusHistory, Review
from app.models.packages import Package
from app.models.payments import Payment, SupplierOrder
from app.models.pricing import CountryShippingRule, DiscountCode, PricingSetting
from app.models.tracking_events import TrackingEvent
from app.models.warehouse import Warehouse
from app.services.cart_breakdown import CartLineInput, calculate_cart_breakdown
from app.services.country_catalog import ensure_country_seed_data
from app.services.exchange_rate import convert_usd_to_currency, get_admin_usd_to_currency_rate

DEMO_PASSWORD = "DemoHair123!"
LEGACY_SAMPLE_PRODUCT_VIDEO_URL = (
    "https://interactive-examples.mdn.mozilla.net/media/cc0-videos/flower.mp4"
)

ACCOUNT_SPECS: tuple[dict[str, Any], ...] = (
    {
        "email": "admin@example.com",
        "name": "Demo Admin",
        "role": UserRole.ADMIN,
        "phone": "+254700000100",
        "preferred_country_code": "KE",
    },
    {
        "email": "staff@example.com",
        "name": "Demo Staff",
        "role": UserRole.STAFF,
        "phone": "+254700000101",
        "preferred_country_code": "KE",
    },
    {
        "email": "supplier@example.com",
        "name": "Lotus Raw Hair Supplier",
        "role": UserRole.SUPPLIER,
        "phone": "+849000000001",
        "preferred_country_code": "VN",
    },
    {
        "email": "supplier2@example.com",
        "name": "Saigon Lace Studio Supplier",
        "role": UserRole.SUPPLIER,
        "phone": "+849000000002",
        "preferred_country_code": "VN",
    },
    {
        "email": "customer1@example.com",
        "name": "Jane Wanjiku",
        "role": UserRole.CUSTOMER,
        "phone": "+254700000201",
        "preferred_country_code": "KE",
    },
    {
        "email": "customer2@example.com",
        "name": "Amina Otieno",
        "role": UserRole.CUSTOMER,
        "phone": "+254700000202",
        "preferred_country_code": "KE",
    },
    {
        "email": "customer3@example.com",
        "name": "Brian Kamau",
        "role": UserRole.CUSTOMER,
        "phone": "+254700000203",
        "preferred_country_code": "KE",
    },
    {
        "email": "cameroon.customer@example.com",
        "name": "Demo Cameroon Customer",
        "role": UserRole.CUSTOMER,
        "phone": "+237600000201",
        "preferred_country_code": "CM",
    },
    {
        "email": "southafrica.customer@example.com",
        "name": "Demo South Africa Customer",
        "role": UserRole.CUSTOMER,
        "phone": "+278200000201",
        "preferred_country_code": "ZA",
    },
    {
        "email": "warehouse@example.com",
        "name": "Demo Vietnam Warehouse",
        "role": UserRole.WAREHOUSE,
        "phone": "+849000000003",
        "preferred_country_code": "VN",
        "assigned_country_code": "VN",
    },
    {
        "email": "kenyaops@example.com",
        "name": "Demo Kenya Operations",
        "role": UserRole.KENYA_OPS,
        "phone": "+254700000204",
        "preferred_country_code": "KE",
        "assigned_country_code": "KE",
    },
)

SUPPLIER_SPECS: tuple[dict[str, Any], ...] = (
    {
        "email": "supplier@example.com",
        "name": "Lotus Raw Hair Co.",
        "whatsapp_number": "+849000000001",
        "default_margin_pct": Decimal("15.00"),
    },
    {
        "email": "supplier2@example.com",
        "name": "Saigon Lace Studio",
        "whatsapp_number": "+849000000002",
        "default_margin_pct": Decimal("18.00"),
    },
)

ADDRESS_SPECS: dict[str, dict[str, str]] = {
    "customer1@example.com": {
        "full_name": "Jane Wanjiku",
        "line1": "12 Ngong Road",
        "city": "Nairobi",
        "country_code": "KE",
        "postal_code": "00100",
        "phone": "+254700000201",
        "label": "Nairobi home",
    },
    "customer2@example.com": {
        "full_name": "Amina Otieno",
        "line1": "4 Nyali Road",
        "city": "Mombasa",
        "country_code": "KE",
        "postal_code": "80100",
        "phone": "+254700000202",
        "label": "Mombasa home",
    },
    "customer3@example.com": {
        "full_name": "Brian Kamau",
        "line1": "21 Milimani Road",
        "city": "Kisumu",
        "country_code": "KE",
        "postal_code": "40100",
        "phone": "+254700000203",
        "label": "Kisumu home",
    },
    "cameroon.customer@example.com": {
        "full_name": "Demo Cameroon Customer",
        "line1": "18 Rue Joss",
        "city": "Douala",
        "country_code": "CM",
        "postal_code": "00237",
        "phone": "+237600000201",
        "label": "Douala home",
    },
    "southafrica.customer@example.com": {
        "full_name": "Demo South Africa Customer",
        "line1": "44 Rivonia Road",
        "city": "Johannesburg",
        "country_code": "ZA",
        "postal_code": "2196",
        "phone": "+278200000201",
        "label": "Johannesburg home",
    },
}

PRODUCT_SPECS: tuple[dict[str, Any], ...] = (
    {
        "slug": "luxury-body-wave-wig",
        "name": "Luxury Body Wave Wig",
        "supplier_email": "supplier@example.com",
        "category_slug": "wigs",
        "description": "A soft, bouncy body wave wig made from Vietnamese human hair.",
        "base_price_usd": Decimal("189.00"),
        "base_weight_grams": 320,
        "hair_category": HairCategory.WIG,
        "variants": (
            ("LBW-16", "16 inches", 16, Decimal("0.00"), 12, 320),
            ("LBW-20", "20 inches", 20, Decimal("35.00"), 6, 360),
        ),
    },
    {
        "slug": "straight-bundle-deal",
        "name": "Straight Bundle Deal (3pc)",
        "supplier_email": "supplier@example.com",
        "category_slug": "bundles",
        "description": "Three smooth, double-wefted straight hair bundles from Vietnam.",
        "base_price_usd": Decimal("120.00"),
        "base_weight_grams": 280,
        "hair_category": HairCategory.BULK_HAIR,
        "variants": (
            ("SBD-18", "18 inches", 18, Decimal("0.00"), 20, 280),
            ("SBD-22", "22 inches", 22, Decimal("18.00"), 14, 310),
        ),
    },
    {
        "slug": "curly-hd-lace-closure",
        "name": "Curly HD Lace Closure",
        "supplier_email": "supplier@example.com",
        "category_slug": "closures",
        "description": "A curly HD lace closure with a natural-looking hairline.",
        "base_price_usd": Decimal("75.00"),
        "base_weight_grams": 90,
        "hair_category": HairCategory.CLOSURE,
        "variants": (("CHL-14", "14 inches", 14, Decimal("0.00"), 25, 90),),
    },
    {
        "slug": "deep-wave-frontal",
        "name": "Deep Wave 13x4 Frontal",
        "supplier_email": "supplier2@example.com",
        "category_slug": "closures",
        "description": "A full-width deep wave frontal for a seamless installation.",
        "base_price_usd": Decimal("140.00"),
        "base_weight_grams": 110,
        "hair_category": HairCategory.FRONTAL,
        "variants": (("DWF-16", "16 inches", 16, Decimal("0.00"), 9, 110),),
    },
    {
        "slug": "kinky-curly-extension-set",
        "name": "Kinky Curly Clip-In Set",
        "supplier_email": "supplier2@example.com",
        "category_slug": "bundles",
        "description": "An eight-piece clip-in set in a natural kinky-curly texture.",
        "base_price_usd": Decimal("95.00"),
        "base_weight_grams": 200,
        "hair_category": HairCategory.EXTENSION,
        "variants": (("KCS-16", "16 inches", 16, Decimal("0.00"), 15, 200),),
    },
)

ORDER_SPECS: tuple[dict[str, Any], ...] = (
    {
        "key": "ke-pending",
        "order_number": "ORD-KE-DEMO-001",
        "tracking_number": "VNKE-DEMO-000001",
        "customer_email": "customer1@example.com",
        "country_code": "KE",
        "flow": "pending",
        "age_days": 1,
        "items": (("LBW-16", 1),),
    },
    {
        "key": "ke-production",
        "order_number": "ORD-KE-DEMO-002",
        "tracking_number": "VNKE-DEMO-000002",
        "customer_email": "customer2@example.com",
        "country_code": "KE",
        "flow": "production",
        "age_days": 5,
        "items": (("DWF-16", 1),),
    },
    {
        "key": "ke-customs",
        "order_number": "ORD-KE-DEMO-003",
        "tracking_number": "VNKE-DEMO-000003",
        "customer_email": "customer3@example.com",
        "country_code": "KE",
        "flow": "customs",
        "age_days": 20,
        "items": (("SBD-18", 1), ("KCS-16", 1)),
    },
    {
        "key": "ke-delivered",
        "order_number": "ORD-KE-DEMO-004",
        "tracking_number": "VNKE-DEMO-000004",
        "customer_email": "customer1@example.com",
        "country_code": "KE",
        "flow": "delivered",
        "age_days": 30,
        "items": (("LBW-20", 1),),
    },
    {
        "key": "cm-delivered",
        "order_number": "ORD-CM-DEMO-001",
        "tracking_number": "VNCM-DEMO-000001",
        "customer_email": "cameroon.customer@example.com",
        "country_code": "CM",
        "flow": "delivered",
        "age_days": 24,
        "items": (("CHL-14", 1),),
    },
    {
        "key": "za-delivered",
        "order_number": "ORD-ZA-DEMO-001",
        "tracking_number": "VNZA-DEMO-000001",
        "customer_email": "southafrica.customer@example.com",
        "country_code": "ZA",
        "flow": "delivered",
        "age_days": 27,
        "items": (("KCS-16", 1),),
    },
)

FLOW_STATUS_PATHS: dict[str, tuple[OrderStatus, ...]] = {
    "pending": (OrderStatus.PENDING_PAYMENT,),
    "production": (
        OrderStatus.PENDING_PAYMENT,
        OrderStatus.PAID,
        OrderStatus.SENT_TO_SUPPLIER,
        OrderStatus.SUPPLIER_PROCESSING,
    ),
    "customs": (
        OrderStatus.PENDING_PAYMENT,
        OrderStatus.PAID,
        OrderStatus.SENT_TO_SUPPLIER,
        OrderStatus.SUPPLIER_PROCESSING,
        OrderStatus.READY_FOR_PICKUP,
        OrderStatus.RECEIVED_AT_OFFICE,
        OrderStatus.SHIPPED_INTERNATIONALLY,
        OrderStatus.IN_TRANSIT,
    ),
    "delivered": (
        OrderStatus.PENDING_PAYMENT,
        OrderStatus.PAID,
        OrderStatus.SENT_TO_SUPPLIER,
        OrderStatus.SUPPLIER_PROCESSING,
        OrderStatus.READY_FOR_PICKUP,
        OrderStatus.RECEIVED_AT_OFFICE,
        OrderStatus.SHIPPED_INTERNATIONALLY,
        OrderStatus.IN_TRANSIT,
        OrderStatus.DELIVERED,
    ),
}

STATUS_OFFSETS_DAYS: dict[OrderStatus, Decimal] = {
    OrderStatus.PENDING_PAYMENT: Decimal(0),
    OrderStatus.PAID: Decimal("0.25"),
    OrderStatus.SENT_TO_SUPPLIER: Decimal("0.5"),
    OrderStatus.SUPPLIER_PROCESSING: Decimal(2),
    OrderStatus.READY_FOR_PICKUP: Decimal(6),
    OrderStatus.RECEIVED_AT_OFFICE: Decimal(7),
    OrderStatus.SHIPPED_INTERNATIONALLY: Decimal(8),
    OrderStatus.IN_TRANSIT: Decimal(14),
    OrderStatus.DELIVERED: Decimal(17),
}


def ensure_local_demo_target() -> None:
    """Refuse accidental writes to production or a remote database."""
    settings = get_settings()
    if settings.app_env.lower() not in {"development", "dev", "local", "test"}:
        raise RuntimeError("Demo seed refused: APP_ENV must be development, local, or test.")
    parsed = urlsplit(settings.database_url)
    if parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise RuntimeError("Demo seed refused: DATABASE_URL must point to a local database host.")


def _set_fields(row: Any, fields: dict[str, Any]) -> None:
    for field, value in fields.items():
        setattr(row, field, value)


async def upsert_user(
    db: AsyncSession,
    spec: dict[str, Any],
    password_hash: str,
) -> User:
    user = await db.scalar(select(User).where(User.email == spec["email"]))
    if user is None:
        user = User(
            email=spec["email"], name=spec["name"], role=spec["role"], password_hash=password_hash
        )
        db.add(user)
        await db.flush()

    _set_fields(
        user,
        {
            "email": spec["email"],
            "name": spec["name"],
            "role": spec["role"],
            "phone": spec["phone"],
            "preferred_country_code": spec["preferred_country_code"],
            "assigned_country_code": spec.get("assigned_country_code"),
            "is_active": True,
            "password_hash": password_hash,
        },
    )
    await db.flush()
    return user


async def upsert_supplier(
    db: AsyncSession,
    spec: dict[str, Any],
    user: User,
) -> Supplier:
    supplier = await db.scalar(select(Supplier).where(Supplier.email == spec["email"]))
    if supplier is None:
        supplier = Supplier(
            name=spec["name"],
            country="VN",
            email=spec["email"],
            whatsapp_number=spec["whatsapp_number"],
            default_margin_pct=spec["default_margin_pct"],
            user_id=user.id,
        )
        db.add(supplier)
        await db.flush()

    _set_fields(
        supplier,
        {
            "name": spec["name"],
            "country": "VN",
            "email": spec["email"],
            "whatsapp_number": spec["whatsapp_number"],
            "default_margin_pct": spec["default_margin_pct"],
            "status": "active",
            "user_id": user.id,
        },
    )
    await db.flush()
    return supplier


async def upsert_category(db: AsyncSession, name: str, slug: str) -> Category:
    category = await db.scalar(select(Category).where(Category.slug == slug))
    if category is None:
        category = Category(name=name, slug=slug)
        db.add(category)
        await db.flush()
    else:
        category.name = name
    return category


async def upsert_product(
    db: AsyncSession,
    spec: dict[str, Any],
    supplier: Supplier,
    category: Category,
) -> Product:
    fields = {
        "name": spec["name"],
        "category_id": category.id,
        "supplier_id": supplier.id,
        "description": spec["description"],
        "country_of_origin": "VN",
        "processing_time_days": 7,
        "base_price_usd": spec["base_price_usd"],
        "base_weight_grams": spec["base_weight_grams"],
        "status": ProductStatus.PUBLISHED,
        "stock_type": StockType.MADE_TO_ORDER,
        "hair_category": spec["hair_category"],
    }
    product = await db.scalar(select(Product).where(Product.slug == spec["slug"]))
    if product is None:
        product = Product(slug=spec["slug"], **fields)
        db.add(product)
        await db.flush()
    else:
        _set_fields(product, fields)
        if product.video_url == LEGACY_SAMPLE_PRODUCT_VIDEO_URL:
            product.video_url = None
    await db.flush()

    for sku, length, length_inches, price_delta, stock_qty, weight_grams in spec["variants"]:
        variant = await db.scalar(select(ProductVariant).where(ProductVariant.sku == sku))
        if variant is not None and variant.product_id != product.id:
            raise RuntimeError(f"Demo SKU {sku} already belongs to a different product.")
        if variant is None:
            variant = ProductVariant(product_id=product.id, sku=sku)
            db.add(variant)
        _set_fields(
            variant,
            {
                "product_id": product.id,
                "sku": sku,
                "length": length,
                "length_inches": length_inches,
                "price_delta_usd": price_delta,
                "stock_qty": stock_qty,
                "weight_override_grams": weight_grams,
            },
        )
    await db.flush()
    return product


async def upsert_address(db: AsyncSession, user: User, spec: dict[str, str]) -> Address:
    address = await db.scalar(
        select(Address).where(Address.user_id == user.id, Address.label == spec["label"])
    )
    if address is None:
        address = Address(
            user_id=user.id,
            label=spec["label"],
            **{key: value for key, value in spec.items() if key != "label"},
        )
        db.add(address)
    _set_fields(
        address,
        {
            "user_id": user.id,
            "label": spec["label"],
            "full_name": spec["full_name"],
            "line1": spec["line1"],
            "line2": None,
            "city": spec["city"],
            "country_code": spec["country_code"],
            "postal_code": spec["postal_code"],
            "phone": spec["phone"],
            "is_default": True,
        },
    )
    await db.flush()
    return address


async def upsert_warehouse(
    db: AsyncSession,
    *,
    code: str,
    name: str,
    kind: WarehouseType,
    country: str,
    city: str,
    address: str,
) -> Warehouse:
    warehouse = await db.scalar(select(Warehouse).where(Warehouse.code == code))
    if warehouse is None:
        warehouse = Warehouse(
            code=code, name=name, type=kind, country=country, city=city, address=address
        )
        db.add(warehouse)
    _set_fields(
        warehouse,
        {
            "code": code,
            "name": name,
            "type": kind,
            "country": country,
            "city": city,
            "address": address,
            "is_active": True,
        },
    )
    await db.flush()
    return warehouse


def _event_time(base_time: datetime, days: Decimal) -> datetime:
    return base_time + timedelta(seconds=float(days * Decimal(86400)))


async def upsert_order_status_history(
    db: AsyncSession,
    *,
    order_id,
    from_status: OrderStatus | None,
    to_status: OrderStatus,
    changed_by_id,
    note: str,
    occurred_at: datetime,
) -> None:
    history = await db.scalar(
        select(OrderStatusHistory).where(
            OrderStatusHistory.order_id == order_id,
            OrderStatusHistory.to_status == to_status,
        )
    )
    if history is None:
        history = OrderStatusHistory(order_id=order_id, to_status=to_status)
        db.add(history)
    _set_fields(
        history,
        {
            "order_id": order_id,
            "from_status": from_status,
            "to_status": to_status,
            "changed_by_id": changed_by_id,
            "note": note,
            "created_at": occurred_at,
        },
    )


async def upsert_tracking_event(
    db: AsyncSession,
    *,
    order_id,
    package_id,
    label: str,
    location: str | None,
    note: str | None,
    actor_user_id,
    occurred_at: datetime,
) -> None:
    query = select(TrackingEvent).where(
        TrackingEvent.order_id == order_id,
        TrackingEvent.label == label,
    )
    if package_id is None:
        query = query.where(TrackingEvent.package_id.is_(None))
    else:
        query = query.where(TrackingEvent.package_id == package_id)
    event = await db.scalar(query)
    if event is None:
        event = TrackingEvent(order_id=order_id, label=label)
        db.add(event)
    _set_fields(
        event,
        {
            "order_id": order_id,
            "package_id": package_id,
            "external_shipment_id": None,
            "label": label,
            "location": location,
            "note": note,
            "created_by_id": actor_user_id,
            "occurred_at": occurred_at,
        },
    )


async def upsert_payment(
    db: AsyncSession,
    *,
    order: Order,
    status: PaymentStatus,
    admin: User,
) -> None:
    payment = await db.scalar(
        select(Payment).where(
            Payment.order_id == order.id,
            Payment.provider == PaymentProviderType.BANK_TRANSFER,
        )
    )
    if payment is None:
        payment = Payment(
            order_id=order.id,
            provider=PaymentProviderType.BANK_TRANSFER,
            amount_kes=order.total_amount_kes or Decimal("0.00"),
            currency_code=order.currency_code,
        )
        db.add(payment)
    _set_fields(
        payment,
        {
            "order_id": order.id,
            "provider": PaymentProviderType.BANK_TRANSFER,
            "provider_ref": f"DEMO-TRANSFER-{order.order_number}",
            "currency_code": order.currency_code,
            "amount_kes": order.total_amount_kes or Decimal("0.00"),
            "amount_local": order.total_amount_local,
            "status": status,
            "raw_callback_payload": {"demo_seed": True},
            "proof_of_payment_url": None,
            "confirmed_by_id": admin.id if status == PaymentStatus.SUCCESS else None,
        },
    )


async def upsert_supplier_order(
    db: AsyncSession,
    *,
    order: Order,
    supplier: Supplier,
    supplier_index: int,
    status: SupplierOrderStatus,
    base_time: datetime,
) -> SupplierOrder:
    sub_order_number = f"{order.order_number}-{supplier_index:03d}"
    supplier_order = await db.scalar(
        select(SupplierOrder).where(
            SupplierOrder.order_id == order.id,
            SupplierOrder.supplier_id == supplier.id,
        )
    )
    if supplier_order is None:
        supplier_order = SupplierOrder(
            order_id=order.id,
            supplier_id=supplier.id,
            status=status,
            sub_order_number=sub_order_number,
        )
        db.add(supplier_order)
    _set_fields(
        supplier_order,
        {
            "order_id": order.id,
            "supplier_id": supplier.id,
            "status": status,
            "sub_order_number": sub_order_number,
            "sent_at": _event_time(base_time, Decimal("0.5")),
            "confirmed_at": (
                _event_time(base_time, Decimal(2))
                if status in (SupplierOrderStatus.IN_PRODUCTION, SupplierOrderStatus.READY)
                else None
            ),
            "eta_days": 7,
            "decline_reason": None,
        },
    )
    await db.flush()
    return supplier_order


async def remove_pending_order_supplier_rows(db: AsyncSession, order: Order) -> None:
    """Undo supplier rows created by earlier demo-seed versions for a pending order."""
    rows = list(
        (
            await db.scalars(
                select(SupplierOrder).where(SupplierOrder.order_id == order.id)
            )
        ).all()
    )
    for supplier_order in rows:
        has_package = await db.scalar(
            select(Package.id).where(Package.supplier_order_id == supplier_order.id)
        )
        if has_package is not None:
            raise RuntimeError(
                f"Cannot reset pending demo order {order.order_number}: "
                "a package has already been created for it."
            )
        await db.delete(supplier_order)

    await db.execute(
        delete(TrackingEvent).where(
            TrackingEvent.order_id == order.id,
            TrackingEvent.package_id.is_(None),
            TrackingEvent.label.in_(
                ("Payment Confirmed", "Sent to Supplier", "Supplier Production Started")
            ),
        )
    )


async def upsert_consolidation(
    db: AsyncSession,
    *,
    order: Order,
    order_spec: dict[str, Any],
    vn_warehouse: Warehouse,
    ke_warehouse: Warehouse,
    weight_grams: int,
    package_count: int,
    created_at: datetime,
) -> Consolidation:
    suffix = order_spec["key"].upper()
    consolidation_code = f"CON-VN-{order.shipping_country}-{suffix}"
    shipment_code = f"SHIP-VN-{order.shipping_country}-{suffix}"
    consolidation = await db.scalar(
        select(Consolidation).where(Consolidation.consolidation_code == consolidation_code)
    )
    if consolidation is None:
        consolidation = Consolidation(
            consolidation_code=consolidation_code,
            origin_warehouse_id=vn_warehouse.id,
            destination_country_code=order.shipping_country,
        )
        db.add(consolidation)
        await db.flush()

    flow = order_spec["flow"]
    is_customs = flow == "customs"
    _set_fields(
        consolidation,
        {
            "consolidation_code": consolidation_code,
            "shipment_code": shipment_code,
            "origin_warehouse_id": vn_warehouse.id,
            "destination_warehouse_id": ke_warehouse.id if order.shipping_country == "KE" else None,
            "destination_country_code": order.shipping_country,
            "freight_method": "AIR",
            "freight_provider": "Cherubim Demo Freight",
            "carrier": "Demo Air Cargo",
            "carrier_tracking_reference": f"DEMO-CARRIER-{suffix}",
            "current_location": "Nairobi, Kenya" if is_customs else "Delivered",
            "total_weight_grams": weight_grams,
            "total_volume_cbm": (Decimal("0.0060") * package_count).quantize(Decimal("0.0001")),
            "declared_value_usd": order.subtotal_usd,
            "departure_date": _event_time(created_at, Decimal(9)),
            "estimated_arrival": _event_time(created_at, Decimal(14)),
            "arrival_date": _event_time(created_at, Decimal(14)),
            "status": ConsolidationStatus.ARRIVED if is_customs else ConsolidationStatus.CLOSED,
        },
    )
    await db.flush()
    return consolidation


async def upsert_customs_declaration(
    db: AsyncSession,
    *,
    order: Order,
    consolidation: Consolidation,
    flow: str,
) -> CustomsDeclaration:
    declaration = await db.scalar(
        select(CustomsDeclaration).where(
            CustomsDeclaration.consolidation_id == consolidation.id,
            CustomsDeclaration.package_id.is_(None),
        )
    )
    if declaration is None:
        declaration = CustomsDeclaration(
            consolidation_id=consolidation.id,
            status=CustomsStatus.PREPARING,
        )
        db.add(declaration)
    _set_fields(
        declaration,
        {
            "consolidation_id": consolidation.id,
            "package_id": None,
            "hs_code": "DEMO-HAIR",
            "declared_value_usd": order.subtotal_usd,
            "duty_usd": order.customs_estimate_usd,
            "vat_usd": Decimal("0.00"),
            "status": CustomsStatus.DECLARED if flow == "customs" else CustomsStatus.CLEARED,
            "notes": "Synthetic demo declaration; customs values are for UI testing only.",
        },
    )
    await db.flush()
    return declaration


async def seed_order(
    db: AsyncSession,
    *,
    order_spec: dict[str, Any],
    users: dict[str, User],
    addresses: dict[str, Address],
    suppliers: dict[str, Supplier],
    products_by_id: dict[Any, Product],
    variants_by_sku: dict[str, ProductVariant],
    vn_warehouse: Warehouse,
    ke_warehouse: Warehouse,
) -> Order:
    customer = users[order_spec["customer_email"]]
    address = addresses[order_spec["customer_email"]]
    country_code = order_spec["country_code"]
    flow = order_spec["flow"]
    base_time = datetime.now(UTC) - timedelta(days=order_spec["age_days"])

    variant_specs: list[tuple[ProductVariant, int, Product]] = []
    cart_lines: list[CartLineInput] = []
    for sku, quantity in order_spec["items"]:
        variant = variants_by_sku[sku]
        product = products_by_id[variant.product_id]
        variant_specs.append((variant, quantity, product))
        cart_lines.append(
            CartLineInput(product_id=product.id, variant_id=variant.id, quantity=quantity)
        )

    breakdown_result = await calculate_cart_breakdown(db, cart_lines, country_code)
    breakdown = breakdown_result.breakdown
    country_rule = await db.scalar(
        select(CountryShippingRule).where(CountryShippingRule.country_code == country_code)
    )
    kes_rule = await db.scalar(
        select(CountryShippingRule).where(CountryShippingRule.country_code == "KE")
    )
    if country_rule is None or kes_rule is None:
        raise RuntimeError(f"Missing country pricing rule for {country_code} or KE.")

    currency_code = country_rule.currency_code
    exchange_rate = await get_admin_usd_to_currency_rate(db, currency_code)
    kes_rate = await get_admin_usd_to_currency_rate(db, "KES")
    total_amount_local = convert_usd_to_currency(
        breakdown.total_amount_usd,
        exchange_rate,
        decimal_places=country_rule.decimal_places,
    )
    total_amount_kes = convert_usd_to_currency(
        breakdown.total_amount_usd,
        kes_rate,
        decimal_places=kes_rule.decimal_places,
    )
    current_status = FLOW_STATUS_PATHS[flow][-1]

    order = await db.scalar(select(Order).where(Order.order_number == order_spec["order_number"]))
    if order is None:
        order = Order(
            order_number=order_spec["order_number"],
            tracking_number=order_spec["tracking_number"],
            user_id=customer.id,
            status=current_status,
            subtotal_usd=breakdown.subtotal_usd,
            shipping_fee_usd=breakdown.shipping_fee_usd,
            handling_fee_usd=breakdown.handling_fee_usd,
            packaging_fee_usd=breakdown.packaging_fee_usd,
            customs_estimate_usd=breakdown.customs_estimate_usd,
            subtotal_supplier_usd=breakdown.supplier_subtotal_usd,
            platform_margin_usd=breakdown.platform_margin_usd,
            total_amount_usd=breakdown.total_amount_usd,
            exchange_rate_applied=exchange_rate,
            total_amount_kes=total_amount_kes,
            total_amount_local=total_amount_local,
            currency="USD",
            currency_code=currency_code,
            shipping_country=country_code,
            shipping_address={
                "full_name": address.full_name,
                "email": customer.email,
                "line1": address.line1,
                "line2": address.line2,
                "city": address.city,
                "country_code": address.country_code,
                "postal_code": address.postal_code,
                "phone": address.phone,
            },
        )
        db.add(order)
        await db.flush()

    _set_fields(
        order,
        {
            "order_number": order_spec["order_number"],
            "tracking_number": order_spec["tracking_number"],
            "user_id": customer.id,
            "status": current_status,
            "subtotal_usd": breakdown.subtotal_usd,
            "shipping_fee_usd": breakdown.shipping_fee_usd,
            "handling_fee_usd": breakdown.handling_fee_usd,
            "packaging_fee_usd": breakdown.packaging_fee_usd,
            "customs_estimate_usd": breakdown.customs_estimate_usd,
            "subtotal_supplier_usd": breakdown.supplier_subtotal_usd,
            "platform_margin_usd": breakdown.platform_margin_usd,
            "discount_code_id": None,
            "total_amount_usd": breakdown.total_amount_usd,
            "exchange_rate_applied": exchange_rate,
            "total_amount_kes": total_amount_kes,
            "total_amount_local": total_amount_local,
            "currency": "USD",
            "currency_code": currency_code,
            "shipping_country": country_code,
            "shipping_address": {
                "full_name": address.full_name,
                "email": customer.email,
                "line1": address.line1,
                "line2": address.line2,
                "city": address.city,
                "country_code": address.country_code,
                "postal_code": address.postal_code,
                "phone": address.phone,
            },
            "created_at": base_time,
            "updated_at": _event_time(base_time, STATUS_OFFSETS_DAYS[current_status]),
        },
    )
    await db.flush()

    resolved_by_variant = {
        (line.product_id, line.variant_id): line for line in breakdown_result.resolved_lines
    }
    grouped_items: dict[Any, list[tuple[Product, ProductVariant, int, Any]]] = defaultdict(list)
    for variant, quantity, product in variant_specs:
        resolved = resolved_by_variant[(product.id, variant.id)]
        item = await db.scalar(
            select(OrderItem).where(
                OrderItem.order_id == order.id,
                OrderItem.product_id == product.id,
            )
        )
        if item is None:
            item = OrderItem(order_id=order.id, product_id=product.id, quantity=quantity)
            db.add(item)
        _set_fields(
            item,
            {
                "order_id": order.id,
                "product_id": product.id,
                "variant_id": variant.id,
                "quantity": quantity,
                "unit_price_usd_at_purchase": resolved.retail_unit_price_usd,
                "supplier_unit_cost_usd": resolved.supplier_unit_cost_usd,
                "line_total_usd": resolved.retail_unit_price_usd * quantity,
            },
        )
        grouped_items[product.supplier_id].append((product, variant, quantity, resolved))
    await db.flush()

    await upsert_payment(
        db,
        order=order,
        status=PaymentStatus.INITIATED if flow == "pending" else PaymentStatus.SUCCESS,
        admin=users["admin@example.com"],
    )

    supplier_orders_by_id: dict[Any, SupplierOrder] = {}
    ordered_supplier_ids = list(grouped_items)
    if flow == "pending":
        await remove_pending_order_supplier_rows(db, order)
    else:
        supplier_status = (
            SupplierOrderStatus.IN_PRODUCTION
            if flow == "production"
            else SupplierOrderStatus.READY
        )
        for index, supplier_id in enumerate(ordered_supplier_ids, start=1):
            supplier = next(item for item in suppliers.values() if item.id == supplier_id)
            supplier_orders_by_id[supplier_id] = await upsert_supplier_order(
                db,
                order=order,
                supplier=supplier,
                supplier_index=index,
                status=supplier_status,
                base_time=base_time,
            )

    history_path = FLOW_STATUS_PATHS[flow]
    first_supplier_id = next(iter(grouped_items))
    supplier_actor = next(
        user
        for user in users.values()
        if user.id
        == next(
            supplier.user_id for supplier in suppliers.values() if supplier.id == first_supplier_id
        )
    )
    for index, status in enumerate(history_path):
        previous = history_path[index - 1] if index else None
        actor_id = None
        if status in (OrderStatus.PAID, OrderStatus.SENT_TO_SUPPLIER):
            actor_id = users["admin@example.com"].id
        elif status in (OrderStatus.SUPPLIER_PROCESSING, OrderStatus.READY_FOR_PICKUP):
            actor_id = supplier_actor.id
        elif status in (OrderStatus.RECEIVED_AT_OFFICE, OrderStatus.SHIPPED_INTERNATIONALLY):
            actor_id = users["warehouse@example.com"].id
        elif status == OrderStatus.DELIVERED and country_code == "KE":
            actor_id = users["kenyaops@example.com"].id

        await upsert_order_status_history(
            db,
            order_id=order.id,
            from_status=previous,
            to_status=status,
            changed_by_id=actor_id,
            note=f"Demo seed: {status.value.replace('_', ' ').title()}",
            occurred_at=_event_time(base_time, STATUS_OFFSETS_DAYS[status]),
        )

    await upsert_tracking_event(
        db,
        order_id=order.id,
        package_id=None,
        label="Order Placed",
        location="Online",
        note="Demo order submitted by customer.",
        actor_user_id=customer.id,
        occurred_at=base_time,
    )
    if flow != "pending":
        await upsert_tracking_event(
            db,
            order_id=order.id,
            package_id=None,
            label="Payment Confirmed",
            location="Online",
            note="Synthetic demo bank-transfer confirmation.",
            actor_user_id=users["admin@example.com"].id,
            occurred_at=_event_time(base_time, Decimal("0.25")),
        )
        await upsert_tracking_event(
            db,
            order_id=order.id,
            package_id=None,
            label="Sent to Supplier",
            location="Vietnam",
            note="Supplier fulfilment records created for the order.",
            actor_user_id=users["admin@example.com"].id,
            occurred_at=_event_time(base_time, Decimal("0.5")),
        )
        await upsert_tracking_event(
            db,
            order_id=order.id,
            package_id=None,
            label="Supplier Production Started",
            location="Vietnam",
            note="Supplier accepted the demo order.",
            actor_user_id=supplier_actor.id,
            occurred_at=_event_time(base_time, Decimal(2)),
        )

    if flow in {"customs", "delivered"}:
        package_groups = list(grouped_items.items())
        total_weight = sum(
            (variant.weight_override_grams or product.base_weight_grams) * quantity
            for group in grouped_items.values()
            for product, variant, quantity, _resolved in group
        )
        consolidation = await upsert_consolidation(
            db,
            order=order,
            order_spec=order_spec,
            vn_warehouse=vn_warehouse,
            ke_warehouse=ke_warehouse,
            weight_grams=total_weight,
            package_count=len(package_groups),
            created_at=base_time,
        )
        await upsert_customs_declaration(
            db,
            order=order,
            consolidation=consolidation,
            flow=flow,
        )

        for package_index, (supplier_id, supplier_items) in enumerate(package_groups, start=1):
            supplier_order = supplier_orders_by_id[supplier_id]
            supplier = next(item for item in suppliers.values() if item.id == supplier_id)
            package_code = f"PKG-DEMO-{order_spec['key'].upper()}-{package_index:03d}"
            package = await db.scalar(select(Package).where(Package.package_code == package_code))
            if package is None:
                package = Package(
                    package_code=package_code,
                    order_id=order.id,
                    supplier_order_id=supplier_order.id,
                    warehouse_id=vn_warehouse.id,
                    consolidation_id=consolidation.id,
                )
                db.add(package)
                await db.flush()
            if package.order_id != order.id:
                raise RuntimeError(f"Demo package {package_code} already belongs to another order.")

            package_weight = sum(
                (variant.weight_override_grams or product.base_weight_grams) * quantity
                for product, variant, quantity, _resolved in supplier_items
            )
            received_at = _event_time(base_time, Decimal(7))
            final_package_status = (
                PackageStatus.AT_CUSTOMS_KENYA if flow == "customs" else PackageStatus.DELIVERED
            )
            _set_fields(
                package,
                {
                    "package_code": package_code,
                    "order_id": order.id,
                    "external_shipment_id": None,
                    "supplier_order_id": supplier_order.id,
                    "warehouse_id": vn_warehouse.id,
                    "consolidation_id": consolidation.id,
                    "weight_grams": package_weight,
                    "weight_kg": (Decimal(package_weight) / Decimal(1000)).quantize(
                        Decimal("0.001")
                    ),
                    "length_cm": Decimal("30.00"),
                    "width_cm": Decimal("20.00"),
                    "height_cm": Decimal("10.00"),
                    "volume_cbm": Decimal("0.0060"),
                    "qc_status": PackageQCStatus.PASSED,
                    "condition": PackageCondition.GOOD,
                    "photo_urls": [],
                    "location_code": ("KE-CUSTOMS-01" if flow == "customs" else None),
                    "notes": "Seeded demo package; no physical parcel exists.",
                    "status": final_package_status,
                    "received_at": received_at,
                    "received_by_id": users["warehouse@example.com"].id,
                    "label_printed_at": received_at + timedelta(hours=1),
                    "label_reprint_count": 0,
                },
            )
            await db.flush()

            package_events: list[tuple[str, str, str, Any, Decimal]] = [
                (
                    "Supplier Dispatched",
                    supplier.name,
                    "Supplier parcel handed to the Vietnam warehouse.",
                    supplier.user_id,
                    Decimal("6.5"),
                ),
                (
                    "Received at Cherubim Vietnam Warehouse",
                    "Ho Chi Minh City, Vietnam",
                    "Warehouse receipt recorded.",
                    users["warehouse@example.com"].id,
                    Decimal(7),
                ),
                (
                    "Package Verified",
                    "Ho Chi Minh City, Vietnam",
                    "Quality check passed.",
                    users["warehouse@example.com"].id,
                    Decimal("7.25"),
                ),
                (
                    "Consolidated for Export",
                    "Ho Chi Minh City, Vietnam",
                    f"Added to {consolidation.consolidation_code}.",
                    users["warehouse@example.com"].id,
                    Decimal(8),
                ),
                (
                    "Departed Vietnam",
                    "Ho Chi Minh City, Vietnam",
                    f"International shipment {consolidation.shipment_code} departed.",
                    None,
                    Decimal(9),
                ),
                (
                    "Arrived at Destination Customs",
                    "Nairobi, Kenya" if country_code == "KE" else address.city,
                    "Shipment arrived for destination customs processing.",
                    users["kenyaops@example.com"].id if country_code == "KE" else None,
                    Decimal(14),
                ),
            ]
            if flow == "delivered":
                package_events.extend(
                    [
                        (
                            "Customs Cleared",
                            address.city,
                            "Synthetic demo customs clearance recorded.",
                            users["kenyaops@example.com"].id if country_code == "KE" else None,
                            Decimal(15),
                        ),
                        (
                            "Delivered to Customer",
                            address.city,
                            f"Delivered to {address.full_name}.",
                            users["kenyaops@example.com"].id if country_code == "KE" else None,
                            Decimal(17),
                        ),
                    ]
                )
            elif flow == "customs":
                package_events.append(
                    (
                        "Customs Declaration Submitted",
                        "Nairobi, Kenya",
                        "Declaration is awaiting customs clearance.",
                        users["kenyaops@example.com"].id,
                        Decimal(15),
                    )
                )

            for label, location, note, actor_id, event_day in package_events:
                await upsert_tracking_event(
                    db,
                    order_id=order.id,
                    package_id=package.id,
                    label=label,
                    location=location,
                    note=note,
                    actor_user_id=actor_id,
                    occurred_at=_event_time(base_time, event_day),
                )

    await db.flush()
    return order


async def seed_demo_data() -> tuple[list[User], list[Order]]:
    ensure_local_demo_target()
    password_hash = hash_password(DEMO_PASSWORD)

    async with async_session_factory() as db:
        async with db.begin():
            users: dict[str, User] = {}
            for spec in ACCOUNT_SPECS:
                users[spec["email"]] = await upsert_user(db, spec, password_hash)

            suppliers: dict[str, Supplier] = {}
            for spec in SUPPLIER_SPECS:
                suppliers[spec["email"]] = await upsert_supplier(
                    db,
                    spec,
                    users[spec["email"]],
                )

            categories = {
                "wigs": await upsert_category(db, "Wigs", "wigs"),
                "bundles": await upsert_category(db, "Bundles", "bundles"),
                "closures": await upsert_category(db, "Closures", "closures"),
            }
            await db.flush()

            products_by_slug: dict[str, Product] = {}
            variants_by_sku: dict[str, ProductVariant] = {}
            for spec in PRODUCT_SPECS:
                product = await upsert_product(
                    db,
                    spec,
                    suppliers[spec["supplier_email"]],
                    categories[spec["category_slug"]],
                )
                products_by_slug[spec["slug"]] = product
                for sku, *_variant_fields in spec["variants"]:
                    variant = await db.scalar(
                        select(ProductVariant).where(ProductVariant.sku == sku)
                    )
                    assert variant is not None
                    variants_by_sku[sku] = variant

            products_by_id = {product.id: product for product in products_by_slug.values()}
            addresses = {
                email: await upsert_address(db, users[email], spec)
                for email, spec in ADDRESS_SPECS.items()
            }

            vn_warehouse = await upsert_warehouse(
                db,
                code="CHERUBIM-VN",
                name="Cherubim Vietnam Warehouse",
                kind=WarehouseType.VN,
                country="VN",
                city="Ho Chi Minh City",
                address="Demo warehouse address, District 7",
            )
            ke_warehouse = await upsert_warehouse(
                db,
                code="NAIROBI-KE",
                name="Nairobi Kenya Operations Hub",
                kind=WarehouseType.KE,
                country="KE",
                city="Nairobi",
                address="Demo collection hub, Nairobi CBD",
            )

            await ensure_country_seed_data(db, users["admin@example.com"].id)
            if await db.get(PricingSetting, "global") is None:
                db.add(PricingSetting(id="global"))

            # Preserve the older sample US corridor for local UI exploration.
            us_rule = await db.scalar(
                select(CountryShippingRule).where(CountryShippingRule.country_code == "US")
            )
            if us_rule is None:
                db.add(
                    CountryShippingRule(
                        country_code="US",
                        country_name="United States",
                        currency_code="USD",
                        currency_symbol="USD",
                        decimal_places=2,
                        base_fee_usd=Decimal("10.00"),
                        per_kg_fee_usd=Decimal("5.00"),
                        customs_rate_pct=Decimal("0.00"),
                        estimated_days_min=7,
                        estimated_days_max=14,
                    )
                )

            welcome = await db.scalar(select(DiscountCode).where(DiscountCode.code == "WELCOME10"))
            if welcome is None:
                welcome = DiscountCode(
                    code="WELCOME10",
                    type=DiscountType.PERCENT,
                    value=Decimal("10.00"),
                )
                db.add(welcome)
            _set_fields(
                welcome,
                {
                    "code": "WELCOME10",
                    "type": DiscountType.PERCENT,
                    "value": Decimal("10.00"),
                    "expires_at": datetime.now(UTC) + timedelta(days=365),
                    "active": True,
                },
            )
            await db.flush()

            orders: list[Order] = []
            for spec in ORDER_SPECS:
                orders.append(
                    await seed_order(
                        db,
                        order_spec=spec,
                        users=users,
                        addresses=addresses,
                        suppliers=suppliers,
                        products_by_id=products_by_id,
                        variants_by_sku=variants_by_sku,
                        vn_warehouse=vn_warehouse,
                        ke_warehouse=ke_warehouse,
                    )
                )

            # The reviewer owns the delivered Kenya sample order and bought
            # the product being reviewed, so the sample review is coherent too.
            first_product = products_by_slug["luxury-body-wave-wig"]
            customer = users["customer1@example.com"]
            delivered_order = next(
                order
                for order, spec in zip(orders, ORDER_SPECS, strict=True)
                if spec["key"] == "ke-delivered"
            )
            review = await db.scalar(
                select(Review).where(
                    Review.product_id == first_product.id,
                    Review.user_id == customer.id,
                )
            )
            if review is None:
                review = Review(
                    product_id=first_product.id,
                    user_id=customer.id,
                    rating=5,
                    body="Beautiful texture, arrived well packaged. Highly recommend!",
                )
                db.add(review)
            _set_fields(
                review,
                {
                    "product_id": first_product.id,
                    "user_id": customer.id,
                    "order_id": delivered_order.id,
                    "rating": 5,
                    "body": "Beautiful texture, arrived well packaged. Highly recommend!",
                    "status": ReviewStatus.APPROVED,
                },
            )

        return list(users.values()), orders


async def main() -> None:
    users, orders = await seed_demo_data()
    print("Demo seed complete.")
    print(f"Created or refreshed {len(users)} demo accounts and {len(orders)} demo orders.")
    print(f"Shared password: {DEMO_PASSWORD}")
    print("Login details:")
    for spec in ACCOUNT_SPECS:
        print(f"  {spec['role'].value:10} {spec['email']:40} {DEMO_PASSWORD}")
    print("Country order examples: KE (4), CM (1), ZA (1).")
    print("Product video links use a public sample MP4 and can be replaced with real clips.")
    print("Demo records use synthetic payment and customs data; no external services were called.")


if __name__ == "__main__":
    asyncio.run(main())
