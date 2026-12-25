"""Faz 10 digital wardrobe items and saved outfits tables.

Revision ID: 0008_faz10_wardrobe_and_saved_outfits
Revises: 0007_faz7_quota_ledger_and_reports
Create Date: 2026-12-23 16:25:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008_faz10_wardrobe_and_saved_outfits"
down_revision: str | None = "0007_faz7_quota_ledger_and_reports"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "wardrobe_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("product_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "category_group",
            sa.String(length=24),
            nullable=False,
            server_default="upper",
        ),
        sa.Column("product_snapshot_json", sa.JSON(), nullable=False),
        sa.Column("fit_report_id", sa.Uuid(), nullable=True),
        sa.Column("latest_tryon_job_id", sa.Uuid(), nullable=True),
        sa.Column("personal_note", sa.String(length=500), nullable=False, server_default=""),
        sa.Column(
            "season_tag",
            sa.String(length=24),
            nullable=False,
            server_default="mevsimlik",
        ),
        sa.Column(
            "is_favorite",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "category_group IN ('upper', 'lower', 'dress', 'outerwear')",
            name="ck_wardrobe_items_category_group",
        ),
        sa.CheckConstraint(
            "season_tag IN ('yaz', 'kis', 'mevsimlik')",
            name="ck_wardrobe_items_season_tag",
        ),
        sa.ForeignKeyConstraint(["fit_report_id"], ["fit_reports.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["latest_tryon_job_id"], ["tryon_jobs.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "product_hash", name="uq_wardrobe_items_user_product"),
    )
    op.create_index("ix_wardrobe_items_user_id", "wardrobe_items", ["user_id"], unique=False)
    op.create_index(
        "ix_wardrobe_items_product_hash",
        "wardrobe_items",
        ["product_hash"],
        unique=False,
    )
    op.create_index(
        "ix_wardrobe_items_user_updated",
        "wardrobe_items",
        ["user_id", "updated_at", "id"],
        unique=False,
    )
    op.create_index(
        "ix_wardrobe_items_user_category",
        "wardrobe_items",
        ["user_id", "category_group"],
        unique=False,
    )

    op.create_table(
        "saved_outfits",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("anchor_wardrobe_item_id", sa.Uuid(), nullable=False),
        sa.Column("suggestions_snapshot_json", sa.JSON(), nullable=False),
        sa.Column(
            "occasion",
            sa.String(length=24),
            nullable=False,
            server_default="casual",
        ),
        sa.Column(
            "is_favorite",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "occasion IN ('casual', 'office', 'evening')",
            name="ck_saved_outfits_occasion",
        ),
        sa.ForeignKeyConstraint(
            ["anchor_wardrobe_item_id"],
            ["wardrobe_items.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_saved_outfits_user_id", "saved_outfits", ["user_id"], unique=False)
    op.create_index(
        "ix_saved_outfits_anchor_wardrobe_item_id",
        "saved_outfits",
        ["anchor_wardrobe_item_id"],
        unique=False,
    )
    op.create_index(
        "ix_saved_outfits_user_created",
        "saved_outfits",
        ["user_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_saved_outfits_user_created", table_name="saved_outfits")
    op.drop_index("ix_saved_outfits_anchor_wardrobe_item_id", table_name="saved_outfits")
    op.drop_index("ix_saved_outfits_user_id", table_name="saved_outfits")
    op.drop_table("saved_outfits")

    op.drop_index("ix_wardrobe_items_user_category", table_name="wardrobe_items")
    op.drop_index("ix_wardrobe_items_user_updated", table_name="wardrobe_items")
    op.drop_index("ix_wardrobe_items_product_hash", table_name="wardrobe_items")
    op.drop_index("ix_wardrobe_items_user_id", table_name="wardrobe_items")
    op.drop_table("wardrobe_items")
