"""Faz 2 body_profiles, body_photos and users.last_login_at.

Revision ID: 0003_faz2_body_profile_and_photo
Revises: 0002_faz1_auth_and_security
Create Date: 2026-12-17 11:20:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_faz2_body_profile_and_photo"
down_revision: str | None = "0002_faz1_auth_and_security"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "body_profiles",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("height_cm", sa.Float(), nullable=False),
        sa.Column("weight_kg", sa.Float(), nullable=False),
        sa.Column("chest_cm", sa.Float(), nullable=False),
        sa.Column("waist_cm", sa.Float(), nullable=False),
        sa.Column("hip_cm", sa.Float(), nullable=False),
        sa.Column("shoulder_cm", sa.Float(), nullable=True),
        sa.Column("inseam_cm", sa.Float(), nullable=True),
        sa.Column("body_shape_type", sa.String(length=32), nullable=False),
        sa.Column("units", sa.String(length=8), nullable=False, server_default="cm"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("height_cm >= 120.0 AND height_cm <= 230.0", name="ck_body_height_cm"),
        sa.CheckConstraint("weight_kg >= 30.0 AND weight_kg <= 250.0", name="ck_body_weight_kg"),
        sa.CheckConstraint("chest_cm >= 55.0 AND chest_cm <= 180.0", name="ck_body_chest_cm"),
        sa.CheckConstraint("waist_cm >= 45.0 AND waist_cm <= 170.0", name="ck_body_waist_cm"),
        sa.CheckConstraint("hip_cm >= 55.0 AND hip_cm <= 190.0", name="ck_body_hip_cm"),
        sa.CheckConstraint(
            "shoulder_cm IS NULL OR (shoulder_cm >= 28.0 AND shoulder_cm <= 75.0)",
            name="ck_body_shoulder_cm",
        ),
        sa.CheckConstraint(
            "inseam_cm IS NULL OR (inseam_cm >= 50.0 AND inseam_cm <= 120.0)",
            name="ck_body_inseam_cm",
        ),
        sa.CheckConstraint("units IN ('cm', 'in')", name="ck_body_units"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id"),
    )

    op.create_table(
        "body_photos",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("object_key", sa.String(length=255), nullable=False),
        sa.Column("width", sa.Integer(), nullable=False),
        sa.Column("height", sa.Integer(), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("content_type", sa.String(length=32), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("object_key"),
    )
    op.create_index("ix_body_photos_user_id", "body_photos", ["user_id"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_body_photos_user_id", table_name="body_photos")
    op.drop_table("body_photos")
    op.drop_table("body_profiles")
    op.drop_column("users", "last_login_at")
