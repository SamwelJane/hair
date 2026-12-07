"""add country-aware legal document revisions

Revision ID: b21d98fca637
Revises: 6f4e2b9c1d7a
Create Date: 2026-12-07
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b21d98fca637"
down_revision: str | None = "6f4e2b9c1d7a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "legal_document_revisions",
        sa.Column("document_type", sa.String(length=16), nullable=False),
        sa.Column("country_code", sa.String(length=16), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("translations", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("source_references", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("effective_date", sa.Date(), nullable=True),
        sa.Column("created_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("published_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.CheckConstraint("document_type IN ('privacy', 'terms')", name="ck_legal_document_type"),
        sa.CheckConstraint(
            "status IN ('DRAFT', 'PUBLISHED', 'SUPERSEDED')", name="ck_legal_document_status"
        ),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["published_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "document_type", "country_code", "version", name="uq_legal_document_scope_version"
        ),
    )
    op.create_index(
        "ix_legal_document_public_lookup",
        "legal_document_revisions",
        ["document_type", "country_code", "status", "version"],
        unique=False,
    )
    op.create_index(
        op.f("ix_legal_document_revisions_status"),
        "legal_document_revisions",
        ["status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_legal_document_revisions_status"), table_name="legal_document_revisions")
    op.drop_index("ix_legal_document_public_lookup", table_name="legal_document_revisions")
    op.drop_table("legal_document_revisions")
