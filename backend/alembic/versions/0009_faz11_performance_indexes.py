"""Faz 11 performance indexes and VTON Dead Letter Queue table.

Revision ID: 0009_faz11_performance_indexes
Revises: 0008_faz10_wardrobe_and_saved_outfits
Create Date: 2026-12-23 16:55:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009_faz11_performance_indexes"
down_revision: str | None = "0008_faz10_wardrobe_and_saved_outfits"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "ix_fit_reports_user_created",
        "fit_reports",
        ["user_id", sa.text("created_at DESC")],
        unique=False,
    )
    op.create_index(
        "ix_wardrobe_items_user_favorite",
        "wardrobe_items",
        ["user_id", "is_favorite"],
        unique=False,
    )
    op.create_index(
        "ix_wardrobe_items_user_created",
        "wardrobe_items",
        ["user_id", sa.text("created_at DESC")],
        unique=False,
    )
    op.create_index(
        "ix_tryon_jobs_status_created",
        "tryon_jobs",
        ["status", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_tryon_jobs_status_updated",
        "tryon_jobs",
        ["status", "updated_at"],
        unique=False,
    )
    op.create_index(
        "ix_tryon_jobs_user_created",
        "tryon_jobs",
        ["user_id", sa.text("created_at DESC")],
        unique=False,
    )

    op.create_table(
        "tryon_dead_letters",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("job_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("product_hash", sa.String(length=64), nullable=False),
        sa.Column("garment_category", sa.String(length=24), nullable=False),
        sa.Column("provider_name", sa.String(length=64), nullable=False),
        sa.Column("error_code", sa.String(length=64), nullable=False),
        sa.Column("failure_reason", sa.String(length=300), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["job_id"], ["tryon_jobs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("job_id", name="uq_tryon_dead_letters_job_id"),
    )
    op.create_index("ix_tryon_dlq_created", "tryon_dead_letters", ["created_at"], unique=False)
    op.create_index(
        "ix_tryon_dlq_user_created",
        "tryon_dead_letters",
        ["user_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_tryon_dead_letters_user_id",
        "tryon_dead_letters",
        ["user_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_tryon_dead_letters_user_id", table_name="tryon_dead_letters")
    op.drop_index("ix_tryon_dlq_user_created", table_name="tryon_dead_letters")
    op.drop_index("ix_tryon_dlq_created", table_name="tryon_dead_letters")
    op.drop_table("tryon_dead_letters")

    op.drop_index("ix_tryon_jobs_user_created", table_name="tryon_jobs")
    op.drop_index("ix_tryon_jobs_status_updated", table_name="tryon_jobs")
    op.drop_index("ix_tryon_jobs_status_created", table_name="tryon_jobs")
    op.drop_index("ix_wardrobe_items_user_created", table_name="wardrobe_items")
    op.drop_index("ix_wardrobe_items_user_favorite", table_name="wardrobe_items")
    op.drop_index("ix_fit_reports_user_created", table_name="fit_reports")
