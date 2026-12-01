"""extend_hair_catalog_and_supplier_cost

Revision ID: 28e99a1cb9a1
Revises: e7f1a8c3d902
Create Date: 2026-12-01 15:09:24.101645

"""
from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "28e99a1cb9a1"
down_revision: str | None = "e7f1a8c3d902"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


_NEW_HAIR_CATEGORIES = ("ACCESSORY", "HAIR_CARE", "LACE_ADHESIVE")


def upgrade() -> None:
    bind = op.get_bind()

    with op.get_context().autocommit_block():
        for value in _NEW_HAIR_CATEGORIES:
            op.execute(f"ALTER TYPE hair_category ADD VALUE IF NOT EXISTS '{value}'")

    hair_grade_enum = postgresql.ENUM(
        'RAW_SINGLE_DONOR', 'VIRGIN_UNPROCESSED', 'REMY_STEAM_PROCESSED', 'DYED_BLEACHED_613',
        name='hair_grade', create_type=False,
    )
    hair_grade_enum.create(bind, checkfirst=True)

    lace_type_enum = postgresql.ENUM(
        'HD_LACE', 'TRANSPARENT_LACE', 'SWISS_LACE', 'MEDIUM_BROWN', 'NONE',
        name='lace_type', create_type=False,
    )
    lace_type_enum.create(bind, checkfirst=True)

    lace_size_enum = postgresql.ENUM(
        'FOUR_BY_FOUR', 'FIVE_BY_FIVE', 'SIX_BY_SIX', 'THIRTEEN_BY_FOUR', 'THIRTEEN_BY_SIX', 'THREE_SIXTY', 'FULL_LACE', 'NONE',
        name='lace_size', create_type=False,
    )
    lace_size_enum.create(bind, checkfirst=True)

    cap_size_enum = postgresql.ENUM(
        'SMALL', 'MEDIUM', 'LARGE', 'ADJUSTABLE',
        name='cap_size', create_type=False,
    )
    cap_size_enum.create(bind, checkfirst=True)

    weft_type_enum = postgresql.ENUM(
        'DOUBLE_MACHINE', 'GENIUS_WEFT', 'HAND_TIED', 'PU_SEAMLESS',
        name='weft_type', create_type=False,
    )
    weft_type_enum.create(bind, checkfirst=True)

    op.add_column('order_items', sa.Column('supplier_unit_cost_usd', sa.Numeric(precision=10, scale=2), nullable=True))
    op.add_column('products', sa.Column('hair_grade', hair_grade_enum, nullable=True))
    op.add_column('products', sa.Column('texture_pattern', sa.String(), nullable=True))
    op.add_column('products', sa.Column('lace_type', lace_type_enum, nullable=True))
    op.add_column('products', sa.Column('lace_size', lace_size_enum, nullable=True))
    op.add_column('products', sa.Column('cap_size', cap_size_enum, nullable=True))
    op.add_column('products', sa.Column('weft_type', weft_type_enum, nullable=True))
    op.add_column('products', sa.Column('parting_style', sa.String(), nullable=True))
    op.add_column('products', sa.Column('pieces_per_pack', sa.Integer(), nullable=True))
    op.add_column('products', sa.Column('moq', sa.Integer(), server_default='1', nullable=False))
    op.add_column('products', sa.Column('wholesale_tiers', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('products', sa.Column('pre_plucked', sa.Boolean(), server_default=sa.false(), nullable=False))
    op.add_column('products', sa.Column('bleached_knots', sa.Boolean(), server_default=sa.false(), nullable=False))
    op.add_column('products', sa.Column('baby_hair', sa.Boolean(), server_default=sa.false(), nullable=False))
    op.add_column('products', sa.Column('glueless_elastic_band', sa.Boolean(), server_default=sa.false(), nullable=False))
    op.add_column('products', sa.Column('video_url', sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column('products', 'video_url')
    op.drop_column('products', 'glueless_elastic_band')
    op.drop_column('products', 'baby_hair')
    op.drop_column('products', 'bleached_knots')
    op.drop_column('products', 'pre_plucked')
    op.drop_column('products', 'wholesale_tiers')
    op.drop_column('products', 'moq')
    op.drop_column('products', 'pieces_per_pack')
    op.drop_column('products', 'parting_style')
    op.drop_column('products', 'weft_type')
    op.drop_column('products', 'cap_size')
    op.drop_column('products', 'lace_size')
    op.drop_column('products', 'lace_type')
    op.drop_column('products', 'texture_pattern')
    op.drop_column('products', 'hair_grade')
    op.drop_column('order_items', 'supplier_unit_cost_usd')

    bind = op.get_bind()
    for enum_name in ('weft_type', 'cap_size', 'lace_size', 'lace_type', 'hair_grade'):
        postgresql.ENUM(name=enum_name).drop(bind, checkfirst=True)
