"""Merge production readiness and Vietnam-to-Kenya routing revisions.

Revision ID: d8e4b7a12f30
Revises: 7b9d4ce123a0, c2d7a5e81b44
Create Date: 2026-12-03
"""

from collections.abc import Sequence

from alembic import op

revision: str = "d8e4b7a12f30"
down_revision: tuple[str, str] = ("7b9d4ce123a0", "c2d7a5e81b44")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
