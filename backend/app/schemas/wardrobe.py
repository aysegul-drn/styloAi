import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.fit import FitWarningItem, RegionFitDetail
from app.schemas.outfit import OutfitSeason
from app.schemas.product import FabricComponent, FitType, StretchType

WardrobeCategoryGroup = Literal["upper", "lower", "dress", "outerwear"]
RegionLabel = Literal["tight", "ideal", "relaxed", "loose"]


class WardrobeProductSnapshot(BaseModel):
    product_id: str | None = None
    title: str = Field(min_length=1, max_length=300)
    brand: str | None = Field(default=None, max_length=120)
    category: str = Field(min_length=1, max_length=80)
    image_url: str | None = None
    price: float | None = None
    currency: str | None = Field(default=None, max_length=12)
    fabric: list[FabricComponent] = Field(default_factory=list)
    fit: FitType | None = None
    stretch: StretchType | None = None
    season_tags: list[str] = Field(default_factory=list)


class WardrobeFitSummary(BaseModel):
    report_id: str
    recommended_size: str
    alternative_size: str | None = None
    is_estimated_chart: bool = False
    score: int = Field(ge=0, le=100)
    region_fit: dict[str, RegionFitDetail] = Field(default_factory=dict)
    warnings: list[FitWarningItem] = Field(default_factory=list)
    size_advice: str = ""


class WardrobeUpsertRequest(BaseModel):
    product_id: uuid.UUID | None = None
    product_hash: str | None = Field(default=None, min_length=4, max_length=64)
    product_snapshot: WardrobeProductSnapshot | None = None
    fit_report_id: uuid.UUID | None = None
    latest_tryon_job_id: uuid.UUID | None = None
    personal_note: str | None = Field(default=None, max_length=500)
    season_tag: OutfitSeason | None = None
    is_favorite: bool | None = None


class WardrobeUpdateRequest(BaseModel):
    is_favorite: bool | None = None
    personal_note: str | None = Field(default=None, max_length=500)
    season_tag: OutfitSeason | None = None
    fit_report_id: uuid.UUID | None = None
    latest_tryon_job_id: uuid.UUID | None = None


class WardrobeItemResponse(BaseModel):
    id: str
    product_id: str | None = None
    product_hash: str
    category_group: WardrobeCategoryGroup
    product_snapshot: WardrobeProductSnapshot
    fit_report_id: str | None = None
    fit_summary: WardrobeFitSummary | None = None
    latest_tryon_job_id: str | None = None
    tryon_preview_url: str | None = None
    tryon_expires_in_seconds: int | None = None
    personal_note: str
    season_tag: OutfitSeason
    is_favorite: bool
    upserted: bool = False
    created_at: datetime
    updated_at: datetime


class WardrobeListResponse(BaseModel):
    items: list[WardrobeItemResponse]
    next_cursor: str | None = None
    has_more: bool = False


class WardrobeCompareSide(BaseModel):
    wardrobe_item_id: str
    product_hash: str
    category_group: WardrobeCategoryGroup
    product_snapshot: WardrobeProductSnapshot
    personal_note: str
    season_tag: OutfitSeason
    is_favorite: bool
    fit_score: int | None = None
    recommended_size: str | None = None
    alternative_size: str | None = None
    is_estimated_chart: bool = False
    region_fit: dict[str, RegionFitDetail] = Field(default_factory=dict)
    fabric_summary_tr: str
    warnings: list[FitWarningItem] = Field(default_factory=list)
    tryon_job_id: str | None = None
    tryon_presigned_url: str | None = None
    tryon_expires_in_seconds: int | None = None


class RegionalCompareDiff(BaseModel):
    region: str
    region_label_tr: str
    left_delta_cm: float | None = None
    left_label: RegionLabel | None = None
    right_delta_cm: float | None = None
    right_label: RegionLabel | None = None
    difference_cm: float | None = None


class WardrobeCompareResponse(BaseModel):
    left: WardrobeCompareSide
    right: WardrobeCompareSide
    score_delta: int | None = None
    regional_deltas: list[RegionalCompareDiff] = Field(default_factory=list)
    summary_tr: str
