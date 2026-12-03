"""Add external-shipment erasure verification and session invalidation.

Revision ID: f6310a2d9c44
Revises: d8e4b7a12f30
Create Date: 2026-12-03
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "f6310a2d9c44"
down_revision: str | None = "d8e4b7a12f30"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("session_version", sa.Integer(), server_default="0", nullable=False))

    op.alter_column("data_subject_requests", "user_id", existing_type=postgresql.UUID(as_uuid=True), nullable=True)
    op.add_column(
        "data_subject_requests",
        sa.Column("external_shipment_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "data_subject_requests",
        sa.Column("review_again_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "data_subject_requests",
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "data_subject_requests",
        sa.Column("media_cleanup_pending", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.add_column(
        "data_subject_requests",
        sa.Column(
            "media_cleanup_asset_ids",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
    )
    op.add_column(
        "data_subject_requests",
        sa.Column("processor_cleanup_pending", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.create_foreign_key(
        "fk_dsr_external_shipment",
        "data_subject_requests",
        "external_shipments",
        ["external_shipment_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.add_column(
        "external_shipments",
        sa.Column("privacy_restricted", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.create_check_constraint(
        "ck_data_subject_request_one_subject",
        "data_subject_requests",
        "(user_id IS NOT NULL AND external_shipment_id IS NULL) "
        "OR (user_id IS NULL AND external_shipment_id IS NOT NULL)",
    )
    op.drop_index("uq_data_subject_pending_per_user", table_name="data_subject_requests")
    op.create_index(
        "uq_data_subject_pending_per_user",
        "data_subject_requests",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("user_id IS NOT NULL AND status = 'PENDING'"),
    )
    op.create_index(
        "ix_data_subject_requests_external_shipment_id",
        "data_subject_requests",
        ["external_shipment_id"],
    )
    op.create_index(
        "uq_data_subject_pending_per_external_shipment",
        "data_subject_requests",
        ["external_shipment_id"],
        unique=True,
        postgresql_where=sa.text("external_shipment_id IS NOT NULL AND status = 'PENDING'"),
    )

    op.create_table(
        "external_shipment_erasure_challenges",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("external_shipment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("delivery_channel", sa.String(length=8), nullable=False),
        sa.Column("code_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempt_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "delivery_channel IN ('email', 'phone')", name="ck_external_erasure_challenge_channel"
        ),
        sa.CheckConstraint(
            "attempt_count >= 0 AND attempt_count <= 5", name="ck_external_erasure_challenge_attempts"
        ),
        sa.ForeignKeyConstraint(
            ["external_shipment_id"], ["external_shipments.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_external_shipment_erasure_challenges_external_shipment_id",
        "external_shipment_erasure_challenges",
        ["external_shipment_id"],
    )
    op.create_index(
        "ix_external_erasure_challenge_shipment_expiry",
        "external_shipment_erasure_challenges",
        ["external_shipment_id", "expires_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_external_erasure_challenge_shipment_expiry", table_name="external_shipment_erasure_challenges")
    op.drop_index(
        "ix_external_shipment_erasure_challenges_external_shipment_id",
        table_name="external_shipment_erasure_challenges",
    )
    op.drop_table("external_shipment_erasure_challenges")
    op.drop_index("uq_data_subject_pending_per_external_shipment", table_name="data_subject_requests")
    op.drop_index("ix_data_subject_requests_external_shipment_id", table_name="data_subject_requests")
    op.drop_index("uq_data_subject_pending_per_user", table_name="data_subject_requests")
    op.create_index(
        "uq_data_subject_pending_per_user",
        "data_subject_requests",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("status = 'PENDING'"),
    )
    # External-shipment requests cannot be represented by the old required user_id schema.
    op.execute("DELETE FROM data_subject_requests WHERE external_shipment_id IS NOT NULL")
    op.drop_constraint("ck_data_subject_request_one_subject", "data_subject_requests", type_="check")
    op.drop_constraint(
        "fk_dsr_external_shipment",
        "data_subject_requests",
        type_="foreignkey",
    )
    op.drop_column("external_shipments", "privacy_restricted")
    op.drop_column("data_subject_requests", "processor_cleanup_pending")
    op.drop_column("data_subject_requests", "media_cleanup_asset_ids")
    op.drop_column("data_subject_requests", "media_cleanup_pending")
    op.drop_column("data_subject_requests", "verified_at")
    op.drop_column("data_subject_requests", "review_again_at")
    op.drop_column("data_subject_requests", "external_shipment_id")
    op.alter_column("data_subject_requests", "user_id", existing_type=postgresql.UUID(as_uuid=True), nullable=False)
    op.drop_column("users", "session_version")
