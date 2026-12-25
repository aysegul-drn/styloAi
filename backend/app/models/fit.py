import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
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


class FitReport(Base):
    __tablename__ = "fit_reports"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "profile_version",
            "product_hash",
            name="uq_fit_reports_user_profile_product",
        ),
        Index("ix_fit_reports_user_created", "user_id", desc("created_at")),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
    )
    product_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    profile_version: Mapped[str] = mapped_column(String(64), nullable=False)
    recommended_size: Mapped[str] = mapped_column(String(32), nullable=False)
    alternative_size: Mapped[str | None] = mapped_column(String(32), nullable=True)
    alternative_reason_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_estimated_chart: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    size_scheme: Mapped[str] = mapped_column(String(32), nullable=False, default="alpha")
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    region_fit_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    reasons_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    warnings_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    prompt_version: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )


class FitFeedback(Base):
    __tablename__ = "fit_feedbacks"
    __table_args__ = (
        CheckConstraint(
            "fit_feedback IN ('too_small', 'ideal', 'too_large')",
            name="ck_fit_feedback_value",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("fit_reports.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    fit_feedback: Mapped[str] = mapped_column(String(24), nullable=False)
    region_note: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
