"""Store structured hair product warehouse QC evidence.

Revision ID: c22fd8a3903c
Revises: b88d4ac51f09
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "c22fd8a3903c"
down_revision: str | None = "b88d4ac51f09"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("packages", sa.Column("qc_checklist_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True))


def downgrade() -> None:
    op.drop_column("packages", "qc_checklist_json")
