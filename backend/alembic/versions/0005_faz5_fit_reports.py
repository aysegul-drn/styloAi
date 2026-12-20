"""Faz 5 fit_reports and fit_feedbacks tables.

Revision ID: 0005_faz5_fit_reports
Revises: 0004_faz3_products
Create Date: 2026-12-20 16:55:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_faz5_fit_reports"
down_revision: str | None = "0004_faz3_products"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "fit_reports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("product_hash", sa.String(length=64), nullable=False),
        sa.Column("profile_version", sa.String(length=64), nullable=False),
        sa.Column("recommended_size", sa.String(length=32), nullable=False),
        sa.Column("alternative_size", sa.String(length=32), nullable=True),
        sa.Column("alternative_reason_code", sa.String(length=64), nullable=True),
        sa.Column("is_estimated_chart", sa.Boolean(), nullable=False),
        sa.Column("size_scheme", sa.String(length=32), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("region_fit_json", sa.JSON(), nullable=False),
        sa.Column("reasons_json", sa.JSON(), nullable=False),
        sa.Column("warnings_json", sa.JSON(), nullable=False),
        sa.Column("prompt_version", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "profile_version",
            "product_hash",
            name="uq_fit_reports_user_profile_product",
        ),
    )
    op.create_index("ix_fit_reports_user_id", "fit_reports", ["user_id"], unique=False)
    op.create_index("ix_fit_reports_product_hash", "fit_reports", ["product_hash"], unique=False)

    op.create_table(
        "fit_feedbacks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("report_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("fit_feedback", sa.String(length=24), nullable=False),
        sa.Column("region_note", sa.String(length=200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "fit_feedback IN ('too_small', 'ideal', 'too_large')",
            name="ck_fit_feedback_value",
        ),
        sa.ForeignKeyConstraint(["report_id"], ["fit_reports.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_fit_feedbacks_report_id", "fit_feedbacks", ["report_id"], unique=False)
    op.create_index("ix_fit_feedbacks_user_id", "fit_feedbacks", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_fit_feedbacks_user_id", table_name="fit_feedbacks")
    op.drop_index("ix_fit_feedbacks_report_id", table_name="fit_feedbacks")
    op.drop_table("fit_feedbacks")
    op.drop_index("ix_fit_reports_product_hash", table_name="fit_reports")
    op.drop_index("ix_fit_reports_user_id", table_name="fit_reports")
    op.drop_table("fit_reports")
