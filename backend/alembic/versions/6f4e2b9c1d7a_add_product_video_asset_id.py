"""Store uploaded product video asset IDs."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "6f4e2b9c1d7a"
down_revision: str | None = "f6310a2d9c44"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("products", sa.Column("video_public_id", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("products", "video_public_id")
