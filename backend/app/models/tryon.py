import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.auth import utc_now

GARMENT_CATEGORIES: tuple[str, ...] = ("upper_body", "lower_body", "dresses")

TRYON_JOB_STATES: tuple[str, ...] = (
    "queued",
    "preprocessing",
    "parsing_garment",
    "fitting",
    "postprocessing",
    "done",
    "failed",
    "cancelled",
)


class TryOnJob(Base):
    __tablename__ = "tryon_jobs"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_tryon_jobs_user_idempotency",
        ),
        CheckConstraint(
            "garment_category IN ('upper_body', 'lower_body', 'dresses')",
            name="ck_tryon_jobs_garment_category",
        ),
        CheckConstraint(
            "status IN ('queued', 'preprocessing', 'parsing_garment', 'fitting', "
            "'postprocessing', 'done', 'failed', 'cancelled')",
            name="ck_tryon_jobs_status",
        ),
        CheckConstraint(
            "stage IN ('queued', 'preprocessing', 'parsing_garment', 'fitting', "
            "'postprocessing', 'done', 'failed', 'cancelled')",
            name="ck_tryon_jobs_stage",
        ),
        Index("ix_tryon_jobs_user_status", "user_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    body_photo_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("body_photos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
    )
    product_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    garment_category: Mapped[str] = mapped_column(String(24), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="queued")
    stage: Mapped[str] = mapped_column(String(24), nullable=False, default="queued")
    provider_name: Mapped[str] = mapped_column(String(64), nullable=False)
    provider_job_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    result_object_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    cost_units: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
