"""Add ordered parcel route legs and country-neutral transit/customs states.

Revision ID: c2d7a5e81b44
Revises: 9b32c6f18a4d
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c2d7a5e81b44"
down_revision: str | None = "9b32c6f18a4d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TYPE package_status ADD VALUE IF NOT EXISTS 'AT_TRANSIT_HUB'")
    op.execute("ALTER TYPE package_status ADD VALUE IF NOT EXISTS 'AWAITING_CUSTOMS'")
    op.execute("ALTER TYPE warehouse_type ADD VALUE IF NOT EXISTS 'HUB'")

    op.add_column("customs_declarations", sa.Column("country_code", sa.String(length=2), nullable=True))
    op.add_column("customs_declarations", sa.Column("handling_mode", sa.String(length=24), nullable=True))

    op.create_table(
        "package_consolidation_legs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("package_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("consolidation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sequence", sa.Integer(), nullable=False),
        sa.Column("handling_mode", sa.String(length=24), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["package_id"], ["packages.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["consolidation_id"], ["consolidations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("package_id", "sequence", name="uq_package_consolidation_legs_sequence"),
        sa.UniqueConstraint("package_id", "consolidation_id", name="uq_package_consolidation_legs_consolidation"),
    )
    op.create_index(op.f("ix_package_consolidation_legs_package_id"), "package_consolidation_legs", ["package_id"], unique=False)
    op.create_index(op.f("ix_package_consolidation_legs_consolidation_id"), "package_consolidation_legs", ["consolidation_id"], unique=False)
    op.execute(
        """
        INSERT INTO package_consolidation_legs (id, package_id, consolidation_id, sequence, handling_mode)
        SELECT gen_random_uuid(), p.id, p.consolidation_id, 1, 'FINAL_IMPORT'
        FROM packages p
        WHERE p.consolidation_id IS NOT NULL
        ON CONFLICT DO NOTHING
        """
    )
    op.execute(
        """
        UPDATE customs_declarations cd
        SET country_code = c.destination_country_code,
            handling_mode = 'FINAL_IMPORT'
        FROM consolidations c
        WHERE cd.consolidation_id = c.id
        """
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_package_consolidation_legs_consolidation_id"), table_name="package_consolidation_legs")
    op.drop_index(op.f("ix_package_consolidation_legs_package_id"), table_name="package_consolidation_legs")
    op.drop_table("package_consolidation_legs")
    op.drop_column("customs_declarations", "handling_mode")
    op.drop_column("customs_declarations", "country_code")
