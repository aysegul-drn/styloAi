"""Faz 7 VTON quota ledger, deduplication columns, and AI content reports.

Revision ID: 0007_faz7_quota_ledger_and_reports
Revises: 0006_faz6_tryon_jobs
Create Date: 2026-12-21 17:10:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007_faz7_quota_ledger_and_reports"
down_revision: str | None = "0006_faz6_tryon_jobs"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "tryon_jobs",
        sa.Column("body_photo_hash", sa.String(length=64), nullable=False, server_default=""),
    )
    op.add_column(
        "tryon_jobs",
        sa.Column(
            "quota_settled",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.create_index(
        "ix_tryon_jobs_dedup_lookup",
        "tryon_jobs",
        ["user_id", "body_photo_hash", "product_hash", "garment_category", "status"],
        unique=False,
    )

    op.create_table(
        "cost_ledger",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("job_id", sa.Uuid(), nullable=True),
        sa.Column("entry_type", sa.String(length=24), nullable=False),
        sa.Column("delta_units", sa.Integer(), nullable=False),
        sa.Column("provider_cost_units", sa.Integer(), nullable=False),
        sa.Column("provider_name", sa.String(length=64), nullable=False),
        sa.Column("reason_code", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "entry_type IN ('reserve', 'commit', 'refund', 'cache_hit')",
            name="ck_cost_ledger_entry_type",
        ),
        sa.ForeignKeyConstraint(["job_id"], ["tryon_jobs.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_cost_ledger_user_id", "cost_ledger", ["user_id"], unique=False)
    op.create_index("ix_cost_ledger_job_id", "cost_ledger", ["job_id"], unique=False)
    op.create_index(
        "ix_cost_ledger_user_created",
        "cost_ledger",
        ["user_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "tryon_reports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("job_id", sa.Uuid(), nullable=False),
        sa.Column("reporter_hash", sa.String(length=64), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=True),
        sa.Column("product_hash", sa.String(length=64), nullable=False),
        sa.Column("reason", sa.String(length=32), nullable=False),
        sa.Column("description_sanitized", sa.String(length=300), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "reason IN ('inappropriate', 'distorted', 'wrong_garment', 'other')",
            name="ck_tryon_reports_reason",
        ),
        sa.ForeignKeyConstraint(["job_id"], ["tryon_jobs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("job_id", "reporter_hash", name="uq_tryon_reports_job_reporter"),
    )
    op.create_index("ix_tryon_reports_job_id", "tryon_reports", ["job_id"], unique=False)
    op.create_index(
        "ix_tryon_reports_reporter_hash",
        "tryon_reports",
        ["reporter_hash"],
        unique=False,
    )
    op.create_index(
        "ix_tryon_reports_product_hash",
        "tryon_reports",
        ["product_hash"],
        unique=False,
    )

    op.create_table(
        "tryon_product_quality_flags",
        sa.Column("product_hash", sa.String(length=64), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=True),
        sa.Column("report_count", sa.Integer(), nullable=False),
        sa.Column("flagged_for_review", sa.Boolean(), nullable=False),
        sa.Column("last_reason", sa.String(length=32), nullable=True),
        sa.Column("flagged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("product_hash"),
    )


def downgrade() -> None:
    op.drop_table("tryon_product_quality_flags")
    op.drop_index("ix_tryon_reports_product_hash", table_name="tryon_reports")
    op.drop_index("ix_tryon_reports_reporter_hash", table_name="tryon_reports")
    op.drop_index("ix_tryon_reports_job_id", table_name="tryon_reports")
    op.drop_table("tryon_reports")
    op.drop_index("ix_cost_ledger_user_created", table_name="cost_ledger")
    op.drop_index("ix_cost_ledger_job_id", table_name="cost_ledger")
    op.drop_index("ix_cost_ledger_user_id", table_name="cost_ledger")
    op.drop_table("cost_ledger")
    op.drop_index("ix_tryon_jobs_dedup_lookup", table_name="tryon_jobs")
    op.drop_column("tryon_jobs", "quota_settled")
    op.drop_column("tryon_jobs", "body_photo_hash")
