"""Add reviewed account erasure request workflow.

Revision ID: b88d4ac51f09
Revises: ed9a514b01cf
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "b88d4ac51f09"
down_revision: str | None = "ed9a514b01cf"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "data_subject_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="PENDING", nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reviewed_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("resolution_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("status IN ('PENDING', 'RETAINED', 'FULFILLED')", name="ck_data_subject_request_status"),
        sa.ForeignKeyConstraint(["reviewed_by_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_data_subject_requests_user_id", "data_subject_requests", ["user_id"])
    op.create_index("ix_data_subject_requests_status", "data_subject_requests", ["status"])
    op.create_index(
        "uq_data_subject_pending_per_user",
        "data_subject_requests",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("status = 'PENDING'"),
    )


def downgrade() -> None:
    op.drop_index("ix_data_subject_requests_status", table_name="data_subject_requests")
    op.drop_index("uq_data_subject_pending_per_user", table_name="data_subject_requests")
    op.drop_index("ix_data_subject_requests_user_id", table_name="data_subject_requests")
    op.drop_table("data_subject_requests")
