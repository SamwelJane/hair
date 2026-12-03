"""Harden M-Pesa callback amount and receipt verification.

Revision ID: 4b181e23a400
Revises: 23d548b7b448
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "4b181e23a400"
down_revision: str | None = "23d548b7b448"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("payments", sa.Column("provider_receipt_number", sa.String(), nullable=True))
    op.add_column("payments", sa.Column("provider_amount_kes", sa.Numeric(12, 2), nullable=True))
    op.execute(
        "UPDATE payments SET provider_amount_kes = CEIL(amount_kes) "
        "WHERE provider = 'MPESA' AND provider_amount_kes IS NULL"
    )
    op.create_unique_constraint(
        "uq_payments_provider_receipt", "payments", ["provider", "provider_receipt_number"]
    )


def downgrade() -> None:
    op.drop_constraint("uq_payments_provider_receipt", "payments", type_="unique")
    op.drop_column("payments", "provider_amount_kes")
    op.drop_column("payments", "provider_receipt_number")
