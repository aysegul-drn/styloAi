import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.auth import utc_now

if TYPE_CHECKING:
    from app.models.auth import User


class BodyProfile(Base):
    __tablename__ = "body_profiles"
    __table_args__ = (
        CheckConstraint("height_cm >= 120.0 AND height_cm <= 230.0", name="ck_body_height_cm"),
        CheckConstraint("weight_kg >= 30.0 AND weight_kg <= 250.0", name="ck_body_weight_kg"),
        CheckConstraint("chest_cm >= 55.0 AND chest_cm <= 180.0", name="ck_body_chest_cm"),
        CheckConstraint("waist_cm >= 45.0 AND waist_cm <= 170.0", name="ck_body_waist_cm"),
        CheckConstraint("hip_cm >= 55.0 AND hip_cm <= 190.0", name="ck_body_hip_cm"),
        CheckConstraint(
            "shoulder_cm IS NULL OR (shoulder_cm >= 28.0 AND shoulder_cm <= 75.0)",
            name="ck_body_shoulder_cm",
        ),
        CheckConstraint(
            "inseam_cm IS NULL OR (inseam_cm >= 50.0 AND inseam_cm <= 120.0)",
            name="ck_body_inseam_cm",
        ),
        CheckConstraint("units IN ('cm', 'in')", name="ck_body_units"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    height_cm: Mapped[float] = mapped_column(Float, nullable=False)
    weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    chest_cm: Mapped[float] = mapped_column(Float, nullable=False)
    waist_cm: Mapped[float] = mapped_column(Float, nullable=False)
    hip_cm: Mapped[float] = mapped_column(Float, nullable=False)
    shoulder_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    inseam_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    body_shape_type: Mapped[str] = mapped_column(String(32), nullable=False)
    units: Mapped[str] = mapped_column(String(8), nullable=False, default="cm")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    user: Mapped["User"] = relationship(back_populates="body_profile")


class BodyPhoto(Base):
    __tablename__ = "body_photos"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    object_key: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    content_type: Mapped[str] = mapped_column(String(32), nullable=False, default="image/webp")
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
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

    user: Mapped["User"] = relationship(back_populates="body_photo")
