"""Track package photo asset IDs so privacy erasure can remove the blobs.

Revision ID: 4c279ac1bce1
Revises: c22fd8a3903c
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "4c279ac1bce1"
down_revision: str | None = "c22fd8a3903c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("packages", sa.Column("photo_public_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=True))


def downgrade() -> None:
    op.drop_column("packages", "photo_public_ids")
