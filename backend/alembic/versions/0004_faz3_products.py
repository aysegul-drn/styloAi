"""Faz 3 products table.

Revision ID: 0004_faz3_products
Revises: 0003_faz2_body_profile_and_photo
Create Date: 2026-12-18 11:30:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_faz3_products"
down_revision: str | None = "0003_faz2_body_profile_and_photo"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "products",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("product_hash", sa.String(length=64), nullable=False),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("normalized_url", sa.Text(), nullable=True),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("brand", sa.String(length=120), nullable=True),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("image_url", sa.Text(), nullable=True),
        sa.Column("price", sa.Float(), nullable=True),
        sa.Column("currency", sa.String(length=12), nullable=True),
        sa.Column("fabric_json", sa.JSON(), nullable=False),
        sa.Column("fit", sa.String(length=24), nullable=True),
        sa.Column("neckline", sa.String(length=64), nullable=True),
        sa.Column("length", sa.String(length=64), nullable=True),
        sa.Column("rise", sa.String(length=64), nullable=True),
        sa.Column("stretch", sa.String(length=24), nullable=True),
        sa.Column("size_chart_json", sa.JSON(), nullable=False),
        sa.Column("season_tags_json", sa.JSON(), nullable=False),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_products_product_hash", "products", ["product_hash"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_products_product_hash", table_name="products")
    op.drop_table("products")
