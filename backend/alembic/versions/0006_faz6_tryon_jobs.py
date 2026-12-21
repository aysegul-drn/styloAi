"""Faz 6 tryon_jobs table.

Revision ID: 0006_faz6_tryon_jobs
Revises: 0005_faz5_fit_reports
Create Date: 2026-12-21 16:45:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006_faz6_tryon_jobs"
down_revision: str | None = "0005_faz5_fit_reports"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "tryon_jobs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("body_photo_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=True),
        sa.Column("product_hash", sa.String(length=64), nullable=False),
        sa.Column("garment_category", sa.String(length=24), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("stage", sa.String(length=24), nullable=False),
        sa.Column("provider_name", sa.String(length=64), nullable=False),
        sa.Column("provider_job_id", sa.String(length=128), nullable=True),
        sa.Column("result_object_key", sa.String(length=255), nullable=True),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("cost_units", sa.Integer(), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "garment_category IN ('upper_body', 'lower_body', 'dresses')",
            name="ck_tryon_jobs_garment_category",
        ),
        sa.CheckConstraint(
            "status IN ('queued', 'preprocessing', 'parsing_garment', 'fitting', "
            "'postprocessing', 'done', 'failed', 'cancelled')",
            name="ck_tryon_jobs_status",
        ),
        sa.CheckConstraint(
            "stage IN ('queued', 'preprocessing', 'parsing_garment', 'fitting', "
            "'postprocessing', 'done', 'failed', 'cancelled')",
            name="ck_tryon_jobs_stage",
        ),
        sa.ForeignKeyConstraint(["body_photo_id"], ["body_photos.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_tryon_jobs_user_idempotency",
        ),
    )
    op.create_index("ix_tryon_jobs_user_id", "tryon_jobs", ["user_id"], unique=False)
    op.create_index("ix_tryon_jobs_body_photo_id", "tryon_jobs", ["body_photo_id"], unique=False)
    op.create_index("ix_tryon_jobs_product_hash", "tryon_jobs", ["product_hash"], unique=False)
    op.create_index(
        "ix_tryon_jobs_user_status",
        "tryon_jobs",
        ["user_id", "status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_tryon_jobs_user_status", table_name="tryon_jobs")
    op.drop_index("ix_tryon_jobs_product_hash", table_name="tryon_jobs")
    op.drop_index("ix_tryon_jobs_body_photo_id", table_name="tryon_jobs")
    op.drop_index("ix_tryon_jobs_user_id", table_name="tryon_jobs")
    op.drop_table("tryon_jobs")
