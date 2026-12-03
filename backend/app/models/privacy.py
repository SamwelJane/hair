import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.external_shipments import ExternalShipment


class ExternalShipmentErasureChallenge(Base, UUIDPrimaryKeyMixin, CreatedAtMixin):
    """Short-lived, one-time verification for a public shipment erasure request.

    The submitted contact is never copied here; the challenge stores only the
    matching shipment, delivery channel, keyed code digest, and expiry.
    """

    __tablename__ = "external_shipment_erasure_challenges"
    __table_args__ = (
        CheckConstraint("delivery_channel IN ('email', 'phone')", name="ck_external_erasure_challenge_channel"),
        CheckConstraint("attempt_count >= 0 AND attempt_count <= 5", name="ck_external_erasure_challenge_attempts"),
        Index("ix_external_erasure_challenge_shipment_expiry", "external_shipment_id", "expires_at"),
    )

    external_shipment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("external_shipments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    delivery_channel: Mapped[str] = mapped_column(String(8), nullable=False)
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    external_shipment: Mapped["ExternalShipment"] = relationship()
