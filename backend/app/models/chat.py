import enum
import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, CreatedAtMixin, UpdatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.catalog import Product, Supplier
    from app.models.identity import User
    from app.models.orders import Order


class ChatThreadType(str, enum.Enum):
    PRODUCT_NEGOTIATION = "PRODUCT_NEGOTIATION"
    ORDER_FULFILMENT = "ORDER_FULFILMENT"
    SUPPORT_CONCIERGE = "SUPPORT_CONCIERGE"


class ChatThreadStatus(str, enum.Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"


class ChatTranslationStatus(str, enum.Enum):
    COMPLETED = "COMPLETED"
    PENDING = "PENDING"
    FAILED = "FAILED"


class ChatThread(Base, UUIDPrimaryKeyMixin, CreatedAtMixin, UpdatedAtMixin):
    __tablename__ = "chat_threads"

    thread_type: Mapped[ChatThreadType] = mapped_column(
        Enum(ChatThreadType, name="chat_thread_type"),
        default=ChatThreadType.PRODUCT_NEGOTIATION,
        nullable=False,
    )
    status: Mapped[ChatThreadStatus] = mapped_column(
        Enum(ChatThreadStatus, name="chat_thread_status"),
        default=ChatThreadStatus.OPEN,
        nullable=False,
    )
    country_code: Mapped[str] = mapped_column(String(2), default="KE", nullable=False, index=True)
    subject: Mapped[str] = mapped_column(String, nullable=False)

    customer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("suppliers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    assigned_rep_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    product_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("products.id", ondelete="SET NULL"), nullable=True
    )
    order_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("orders.id", ondelete="SET NULL"), nullable=True, index=True
    )
    last_message_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    customer: Mapped["User | None"] = relationship(foreign_keys=[customer_id])
    assigned_rep: Mapped["User | None"] = relationship(foreign_keys=[assigned_rep_id])
    supplier: Mapped["Supplier | None"] = relationship()
    product: Mapped["Product | None"] = relationship()
    order: Mapped["Order | None"] = relationship()
    messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="thread", cascade="all, delete-orphan", order_by="ChatMessage.created_at"
    )


class ChatMessage(Base, UUIDPrimaryKeyMixin, CreatedAtMixin):
    __tablename__ = "chat_messages"

    thread_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chat_threads.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sender_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    sender_role: Mapped[str] = mapped_column(String, nullable=False)
    sender_alias: Mapped[str] = mapped_column(String, nullable=False)
    source_language: Mapped[str] = mapped_column(String(5), default="en", nullable=False)
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    translations_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    translation_status: Mapped[ChatTranslationStatus] = mapped_column(
        Enum(ChatTranslationStatus, name="chat_translation_status"),
        default=ChatTranslationStatus.COMPLETED,
        nullable=False,
    )
    quoted_unit_price_usd: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    quoted_moq: Mapped[int | None] = mapped_column(Integer, nullable=True)
    attachment_url: Mapped[str | None] = mapped_column(String, nullable=True)

    thread: Mapped[ChatThread] = relationship(back_populates="messages")
    sender: Mapped["User"] = relationship()
