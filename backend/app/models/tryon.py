import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    desc,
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

COST_LEDGER_ENTRY_TYPES: tuple[str, ...] = ("reserve", "commit", "refund", "cache_hit")

TRYON_REPORT_REASONS: tuple[str, ...] = (
    "inappropriate",
    "distorted",
    "wrong_garment",
    "other",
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
        Index("ix_tryon_jobs_status_created", "status", "created_at"),
        Index("ix_tryon_jobs_status_updated", "status", "updated_at"),
        Index("ix_tryon_jobs_user_created", "user_id", desc("created_at")),
        Index(
            "ix_tryon_jobs_dedup_lookup",
            "user_id",
            "body_photo_hash",
            "product_hash",
            "garment_category",
            "status",
        ),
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
    body_photo_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="",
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
    quota_settled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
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


class CostLedgerEntry(Base):
    """F7-3: Immutable quota and provider cost accounting ledger."""

    __tablename__ = "cost_ledger"
    __table_args__ = (
        CheckConstraint(
            "entry_type IN ('reserve', 'commit', 'refund', 'cache_hit')",
            name="ck_cost_ledger_entry_type",
        ),
        Index("ix_cost_ledger_user_created", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("tryon_jobs.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    entry_type: Mapped[str] = mapped_column(String(24), nullable=False)
    delta_units: Mapped[int] = mapped_column(Integer, nullable=False)
    provider_cost_units: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    provider_name: Mapped[str] = mapped_column(String(64), nullable=False)
    reason_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )


class TryOnReport(Base):
    """F7-7: Zero-PII user reports for generative AI try-on outputs (Google Play policy)."""

    __tablename__ = "tryon_reports"
    __table_args__ = (
        UniqueConstraint(
            "job_id",
            "reporter_hash",
            name="uq_tryon_reports_job_reporter",
        ),
        CheckConstraint(
            "reason IN ('inappropriate', 'distorted', 'wrong_garment', 'other')",
            name="ck_tryon_reports_reason",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("tryon_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reporter_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    product_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
    )
    product_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    reason: Mapped[str] = mapped_column(String(32), nullable=False)
    description_sanitized: Mapped[str | None] = mapped_column(String(300), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )


class TryOnProductQualityFlag(Base):
    """F7-7: Tracks products repeatedly flagged for poor/inappropriate VTON output."""

    __tablename__ = "tryon_product_quality_flags"

    product_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    product_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
    )
    report_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    flagged_for_review: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_reason: Mapped[str | None] = mapped_column(String(32), nullable=True)
    flagged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )


class TryOnDeadLetter(Base):
    """F11-5: Dead Letter Queue (DLQ) record for permanently failed or zombie-reaped VTON jobs."""

    __tablename__ = "tryon_dead_letters"
    __table_args__ = (
        Index("ix_tryon_dlq_created", "created_at"),
        Index("ix_tryon_dlq_user_created", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("tryon_jobs.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    garment_category: Mapped[str] = mapped_column(String(24), nullable=False)
    provider_name: Mapped[str] = mapped_column(String(64), nullable=False)
    error_code: Mapped[str] = mapped_column(String(64), nullable=False)
    failure_reason: Mapped[str] = mapped_column(String(300), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
