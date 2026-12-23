import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    Uuid,
    desc,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.auth import utc_now

if TYPE_CHECKING:
    from app.models.auth import User

WARDROBE_CATEGORY_GROUPS: tuple[str, ...] = ("upper", "lower", "dress", "outerwear")
WARDROBE_SEASON_TAGS: tuple[str, ...] = ("yaz", "kis", "mevsimlik")
SAVED_OUTFIT_OCCASIONS: tuple[str, ...] = ("casual", "office", "evening")


class WardrobeItem(Base):
    """F10-1: User's personal digital wardrobe item (deduplicated per user + product_hash)."""

    __tablename__ = "wardrobe_items"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "product_hash",
            name="uq_wardrobe_items_user_product",
        ),
        CheckConstraint(
            "category_group IN ('upper', 'lower', 'dress', 'outerwear')",
            name="ck_wardrobe_items_category_group",
        ),
        CheckConstraint(
            "season_tag IN ('yaz', 'kis', 'mevsimlik')",
            name="ck_wardrobe_items_season_tag",
        ),
        Index("ix_wardrobe_items_user_updated", "user_id", "updated_at", "id"),
        Index("ix_wardrobe_items_user_category", "user_id", "category_group"),
        Index("ix_wardrobe_items_user_favorite", "user_id", "is_favorite"),
        Index("ix_wardrobe_items_user_created", "user_id", desc("created_at")),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    category_group: Mapped[str] = mapped_column(String(24), nullable=False, default="upper")
    product_snapshot_json: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )
    fit_report_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("fit_reports.id", ondelete="SET NULL"),
        nullable=True,
    )
    latest_tryon_job_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tryon_jobs.id", ondelete="SET NULL"),
        nullable=True,
    )
    personal_note: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    season_tag: Mapped[str] = mapped_column(String(24), nullable=False, default="mevsimlik")
    is_favorite: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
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

    user: Mapped["User"] = relationship(back_populates="wardrobe_items")
    saved_outfits: Mapped[list["SavedOutfit"]] = relationship(
        back_populates="anchor_item",
        cascade="all, delete-orphan",
    )


class SavedOutfit(Base):
    """F10-1: Saved outfit combination anchored to a user's wardrobe item."""

    __tablename__ = "saved_outfits"
    __table_args__ = (
        CheckConstraint(
            "occasion IN ('casual', 'office', 'evening')",
            name="ck_saved_outfits_occasion",
        ),
        Index("ix_saved_outfits_user_created", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    anchor_wardrobe_item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("wardrobe_items.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    suggestions_snapshot_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )
    occasion: Mapped[str] = mapped_column(String(24), nullable=False, default="casual")
    is_favorite: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    user: Mapped["User"] = relationship(back_populates="saved_outfits")
    anchor_item: Mapped[WardrobeItem] = relationship(back_populates="saved_outfits")
