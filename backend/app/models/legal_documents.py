import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAtMixin, UpdatedAtMixin, UUIDPrimaryKeyMixin


class LegalDocumentRevision(Base, UUIDPrimaryKeyMixin, CreatedAtMixin, UpdatedAtMixin):
    """One immutable published version, or the editable draft for a legal page scope."""

    __tablename__ = "legal_document_revisions"
    __table_args__ = (
        UniqueConstraint(
            "document_type", "country_code", "version", name="uq_legal_document_scope_version"
        ),
        CheckConstraint("document_type IN ('privacy', 'terms')", name="ck_legal_document_type"),
        CheckConstraint(
            "status IN ('DRAFT', 'PUBLISHED', 'SUPERSEDED')", name="ck_legal_document_status"
        ),
        Index(
            "ix_legal_document_public_lookup",
            "document_type",
            "country_code",
            "status",
            "version",
        ),
    )

    document_type: Mapped[str] = mapped_column(String(16), nullable=False)
    # ISO alpha-2 country code, or GLOBAL for the reviewed interim edition.
    country_code: Mapped[str] = mapped_column(String(16), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="DRAFT", index=True)
    translations: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    source_references: Mapped[list[dict]] = mapped_column(JSONB, nullable=False, default=list)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    published_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
