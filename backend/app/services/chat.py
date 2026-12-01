import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.locale import normalize_locale
from app.core.permissions import effective_rep_country
from app.models.catalog import Product, Supplier
from app.models.chat import (
    ChatMessage,
    ChatThread,
    ChatThreadStatus,
    ChatThreadType,
    ChatTranslationStatus,
)
from app.models.enums import UserRole
from app.models.identity import User
from app.models.orders import Order, OrderItem
from app.services.audit import log_audit
from app.services.country_catalog import COUNTRY_DEFAULTS_MAP
from app.services.translator import translate_message_text


class ChatNotFoundError(Exception):
    pass


class ChatAccessDeniedError(Exception):
    pass


class ChatValidationError(Exception):
    pass


_ROLE_ALIAS_LABELS: dict[str, dict[str, str]] = {
    "SUPPLIER": {
        "en": "Vietnam Hair Specialist",
        "fr": "Spécialiste Cheveux Vietnam",
        "vi": "Chuyên viên Tóc Việt Nam",
    },
    "WAREHOUSE": {
        "en": "Vietnam Warehouse Desk",
        "fr": "Entrepôt Vietnam",
        "vi": "Kho Việt Nam",
    },
    "ADMIN": {
        "en": "Hiar Concierge Desk",
        "fr": "Conciergerie Hiar",
        "vi": "Bộ phận Hỗ trợ Hiar",
    },
    "STAFF": {
        "en": "Hiar Concierge Desk",
        "fr": "Conciergerie Hiar",
        "vi": "Bộ phận Hỗ trợ Hiar",
    },
}


def localized_sender_alias(sender_role: str, country_code: str, locale: str, order_number: str | None = None) -> str:
    loc = normalize_locale(locale)
    cc = (country_code or "KE").upper()
    cfg = COUNTRY_DEFAULTS_MAP.get(cc)
    country_name = str(cfg["country_name"]) if cfg else cc

    if sender_role == UserRole.CUSTOMER.value:
        prefix = {"en": "Buyer", "fr": "Acheteur", "vi": "Khách hàng"}.get(loc, "Buyer")
        return f"{prefix} #{order_number}" if order_number else f"{prefix} ({cc})"

    if sender_role in (UserRole.COUNTRY_REP.value, UserRole.KENYA_OPS.value):
        if loc == "fr":
            return f"Représentant {country_name}"
        if loc == "vi":
            return f"Đại diện {country_name}"
        return f"{country_name} Rep"

    return _ROLE_ALIAS_LABELS.get(sender_role, {}).get(loc, "Hiar Specialist")


def counterpart_alias_for_viewer(thread: ChatThread, viewer: User, viewer_locale: str) -> str:
    loc = normalize_locale(viewer_locale)
    order_number = thread.order.order_number if thread.order else None
    if viewer.role == UserRole.CUSTOMER:
        if thread.thread_type == ChatThreadType.SUPPORT_CONCIERGE:
            return localized_sender_alias(UserRole.COUNTRY_REP.value, thread.country_code, loc, order_number)
        if thread.thread_type == ChatThreadType.ORDER_FULFILMENT and thread.supplier_id is None:
            return localized_sender_alias(UserRole.WAREHOUSE.value, thread.country_code, loc, order_number)
        return localized_sender_alias(UserRole.SUPPLIER.value, thread.country_code, loc, order_number)

    return localized_sender_alias(UserRole.CUSTOMER.value, thread.country_code, loc, order_number)


async def _supplier_id_for_user(db: AsyncSession, user: User) -> uuid.UUID | None:
    if user.role != UserRole.SUPPLIER:
        return None
    supplier = await db.scalar(select(Supplier).where(Supplier.user_id == user.id))
    return supplier.id if supplier is not None else None


async def assert_thread_access(db: AsyncSession, thread: ChatThread, user: User) -> None:
    if user.role in (UserRole.ADMIN, UserRole.STAFF, UserRole.WAREHOUSE):
        return
    if user.role == UserRole.CUSTOMER:
        if thread.customer_id != user.id:
            raise ChatAccessDeniedError("You do not have access to this conversation.")
        return
    if user.role == UserRole.SUPPLIER:
        sup_id = await _supplier_id_for_user(db, user)
        if sup_id is None or thread.supplier_id != sup_id:
            raise ChatAccessDeniedError("You do not have access to this supplier conversation.")
        return
    if user.role in (UserRole.COUNTRY_REP, UserRole.KENYA_OPS):
        rep_country = effective_rep_country(user)
        if rep_country and thread.country_code != rep_country:
            raise ChatAccessDeniedError(f"This conversation belongs to corridor {thread.country_code}.")
        return
    raise ChatAccessDeniedError("Insufficient permissions for chat.")


def _base_threads_query():
    return select(ChatThread).options(
        selectinload(ChatThread.product),
        selectinload(ChatThread.order),
        selectinload(ChatThread.messages),
    )


async def list_threads_for_user(db: AsyncSession, user: User) -> list[ChatThread]:
    stmt = _base_threads_query()
    if user.role == UserRole.CUSTOMER:
        stmt = stmt.where(ChatThread.customer_id == user.id)
    elif user.role == UserRole.SUPPLIER:
        sup_id = await _supplier_id_for_user(db, user)
        if sup_id is None:
            return []
        stmt = stmt.where(ChatThread.supplier_id == sup_id)
    elif user.role in (UserRole.COUNTRY_REP, UserRole.KENYA_OPS):
        rep_country = effective_rep_country(user)
        if rep_country:
            stmt = stmt.where(ChatThread.country_code == rep_country)
    # ADMIN, STAFF, WAREHOUSE can browse all active corridor threads

    stmt = stmt.order_by(ChatThread.last_message_at.desc()).limit(60)
    return list((await db.execute(stmt)).scalars().all())


async def get_thread_with_messages(db: AsyncSession, thread_id: uuid.UUID, user: User) -> ChatThread:
    thread = await db.scalar(
        _base_threads_query().where(ChatThread.id == thread_id)
    )
    if thread is None:
        raise ChatNotFoundError("Conversation not found.")
    await assert_thread_access(db, thread, user)
    return thread


async def create_or_get_thread(
    db: AsyncSession,
    *,
    user: User,
    thread_type: ChatThreadType,
    product_id: uuid.UUID | None,
    order_id: uuid.UUID | None,
    country_code: str,
    subject: str | None,
    initial_message: str | None,
    source_language: str | None,
) -> ChatThread:
    cc = (country_code or user.preferred_country_code or "KE").strip().upper()
    resolved_supplier_id: uuid.UUID | None = None
    default_subject = subject.strip() if subject and subject.strip() else None

    if product_id is not None:
        product = await db.get(Product, product_id)
        if product is None:
            raise ChatNotFoundError("Product not found.")
        resolved_supplier_id = product.supplier_id
        if not default_subject:
            default_subject = f"Inquiry: {product.name}"

    if order_id is not None:
        order = await db.get(
            Order,
            order_id,
            options=[selectinload(Order.items).selectinload(OrderItem.product)],
        )
        if order is None:
            raise ChatNotFoundError("Order not found.")
        if user.role == UserRole.CUSTOMER and order.user_id != user.id:
            raise ChatAccessDeniedError("You do not have access to that order.")
        cc = order.shipping_country.upper()
        if resolved_supplier_id is None and order.items:
            resolved_supplier_id = order.items[0].product.supplier_id
        if not default_subject:
            default_subject = f"Order Desk: {order.order_number}"

    if not default_subject:
        cfg = COUNTRY_DEFAULTS_MAP.get(cc)
        country_name = str(cfg["country_name"]) if cfg else cc
        default_subject = f"{country_name} Support & Logistics Desk"

    # Reuse existing OPEN thread for identical buyer + product/order + type
    stmt = _base_threads_query().where(
        ChatThread.status == ChatThreadStatus.OPEN,
        ChatThread.thread_type == thread_type,
        ChatThread.country_code == cc,
    )
    if user.role == UserRole.CUSTOMER:
        stmt = stmt.where(ChatThread.customer_id == user.id)
    if product_id is not None:
        stmt = stmt.where(ChatThread.product_id == product_id)
    elif order_id is not None:
        stmt = stmt.where(ChatThread.order_id == order_id)
    else:
        stmt = stmt.where(ChatThread.product_id.is_(None), ChatThread.order_id.is_(None))

    existing = await db.scalar(stmt.order_by(ChatThread.last_message_at.desc()))
    if existing is not None:
        thread = existing
    else:
        thread = ChatThread(
            thread_type=thread_type,
            status=ChatThreadStatus.OPEN,
            country_code=cc,
            subject=default_subject,
            customer_id=user.id if user.role == UserRole.CUSTOMER else None,
            supplier_id=resolved_supplier_id,
            product_id=product_id,
            order_id=order_id,
            last_message_at=datetime.now(UTC),
        )
        db.add(thread)
        await db.commit()
        thread = await get_thread_with_messages(db, thread.id, user)

    if initial_message and initial_message.strip():
        await add_message(
            db,
            thread_id=thread.id,
            user=user,
            body=initial_message,
            source_language=source_language,
        )
        thread = await get_thread_with_messages(db, thread.id, user)

    return thread


async def add_message(
    db: AsyncSession,
    *,
    thread_id: uuid.UUID,
    user: User,
    body: str,
    source_language: str | None = None,
    quoted_unit_price_usd: Decimal | None = None,
    quoted_moq: int | None = None,
) -> tuple[ChatThread, ChatMessage]:
    thread = await get_thread_with_messages(db, thread_id, user)
    if thread.status == ChatThreadStatus.CLOSED:
        raise ChatValidationError("This conversation is closed.")

    if (quoted_unit_price_usd is not None or quoted_moq is not None) and user.role == UserRole.CUSTOMER:
        raise ChatAccessDeniedError("Only suppliers or ops desk can attach an official quote.")

    detected_src, translations_map, _ = await translate_message_text(
        body,
        source_locale=source_language,
        locale_hint=user.preferred_locale,
    )

    order_number = thread.order.order_number if thread.order else None
    stored_alias = localized_sender_alias(user.role.value, thread.country_code, "en", order_number)

    msg = ChatMessage(
        thread_id=thread.id,
        sender_id=user.id,
        sender_role=user.role.value,
        sender_alias=stored_alias,
        source_language=detected_src,
        original_text=body.strip(),
        translations_json=translations_map,
        translation_status=ChatTranslationStatus.COMPLETED,
        quoted_unit_price_usd=quoted_unit_price_usd,
        quoted_moq=quoted_moq,
    )
    db.add(msg)
    thread.last_message_at = datetime.now(UTC)

    if quoted_unit_price_usd is not None or quoted_moq is not None:
        await log_audit(
            db,
            user_id=user.id,
            action="CHAT_OFFICIAL_QUOTE_SENT",
            entity_type="ChatThread",
            entity_id=str(thread.id),
            metadata={
                "quotedUnitPriceUsd": str(quoted_unit_price_usd) if quoted_unit_price_usd is not None else None,
                "quotedMoq": quoted_moq,
            },
        )

    await db.commit()
    await db.refresh(msg)
    await db.refresh(thread)
    return thread, msg


async def close_thread(db: AsyncSession, *, thread_id: uuid.UUID, user: User) -> ChatThread:
    thread = await get_thread_with_messages(db, thread_id, user)
    thread.status = ChatThreadStatus.CLOSED
    await log_audit(
        db,
        user_id=user.id,
        action="CLOSE_CHAT_THREAD",
        entity_type="ChatThread",
        entity_id=str(thread.id),
    )
    await db.commit()
    return await get_thread_with_messages(db, thread.id, user)
