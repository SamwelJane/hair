"""Add market launch gates and verified product tariff rules.

Revision ID: ed9a514b01cf
Revises: 4b181e23a400
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "ed9a514b01cf"
down_revision: str | None = "4b181e23a400"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "country_shipping_rules",
        sa.Column("is_market_ready", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.add_column("country_shipping_rules", sa.Column("market_verification_reference", sa.String(), nullable=True))
    op.add_column("country_shipping_rules", sa.Column("market_verified_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column(
        "country_shipping_rules",
        sa.Column("market_verified_by_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_country_shipping_rules_market_verified_by",
        "country_shipping_rules",
        "users",
        ["market_verified_by_id"],
        ["id"],
    )
    op.add_column("products", sa.Column("customs_hs_code", sa.String(length=24), nullable=True))
    op.create_table(
        "country_tariff_rules",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("country_code", sa.String(length=2), nullable=False),
        sa.Column("hs_code", sa.String(length=24), nullable=False),
        sa.Column("duty_rate_pct", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("import_vat_rate_pct", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("other_levy_rate_pct", sa.Numeric(precision=5, scale=2), server_default="0", nullable=False),
        sa.Column("source_reference", sa.Text(), nullable=False),
        sa.Column("valid_from", sa.Date(), nullable=False),
        sa.Column("valid_until", sa.Date(), nullable=True),
        sa.Column("verified_by_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("duty_rate_pct BETWEEN 0 AND 100", name="ck_country_tariff_duty_rate"),
        sa.CheckConstraint("import_vat_rate_pct BETWEEN 0 AND 100", name="ck_country_tariff_vat_rate"),
        sa.CheckConstraint("other_levy_rate_pct BETWEEN 0 AND 100", name="ck_country_tariff_other_levy_rate"),
        sa.CheckConstraint("valid_until IS NULL OR valid_until >= valid_from", name="ck_country_tariff_validity"),
        sa.ForeignKeyConstraint(["country_code"], ["country_shipping_rules.country_code"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["verified_by_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("country_code", "hs_code", "valid_from", name="uq_country_tariff_effective_date"),
    )
    op.create_index("ix_country_tariff_rules_country_code", "country_tariff_rules", ["country_code"])
    op.create_index("ix_country_tariff_rules_hs_code", "country_tariff_rules", ["hs_code"])


def downgrade() -> None:
    op.drop_index("ix_country_tariff_rules_hs_code", table_name="country_tariff_rules")
    op.drop_index("ix_country_tariff_rules_country_code", table_name="country_tariff_rules")
    op.drop_table("country_tariff_rules")
    op.drop_column("products", "customs_hs_code")
    op.drop_constraint("fk_country_shipping_rules_market_verified_by", "country_shipping_rules", type_="foreignkey")
    op.drop_column("country_shipping_rules", "market_verified_by_id")
    op.drop_column("country_shipping_rules", "market_verified_at")
    op.drop_column("country_shipping_rules", "market_verification_reference")
    op.drop_column("country_shipping_rules", "is_market_ready")
