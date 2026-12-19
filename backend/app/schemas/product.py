from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl

FitType = Literal["slim", "regular", "oversize"]
StretchType = Literal["none", "low", "high"]
ProductSourceType = Literal[
    "link_jsonld",
    "link_og",
    "link_llm",
    "screenshot_vision",
    "user_edited",
]


class FabricComponent(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    pct: float | None = Field(default=None, ge=0.0, le=100.0)


class SizeChartEntry(BaseModel):
    chest: float | None = Field(default=None, ge=30.0, le=220.0)
    waist: float | None = Field(default=None, ge=30.0, le=220.0)
    hip: float | None = Field(default=None, ge=30.0, le=220.0)
    shoulder: float | None = Field(default=None, ge=20.0, le=100.0)
    inseam: float | None = Field(default=None, ge=20.0, le=140.0)
    length: float | None = Field(default=None, ge=20.0, le=220.0)


class ParsedProductPayload(BaseModel):
    """Canonical F3-1 product schema returned by link/screenshot extractors and AI models."""

    title: str = Field(min_length=1, max_length=300)
    brand: str | None = Field(default=None, max_length=120)
    category: str = Field(min_length=1, max_length=80)
    image_url: str | None = Field(default=None, max_length=1000)
    price: float | None = Field(default=None, ge=0.0)
    currency: str | None = Field(default=None, max_length=12)
    fabric: list[FabricComponent] = Field(default_factory=list)
    fit: FitType | None = None
    neckline: str | None = Field(default=None, max_length=64)
    length: str | None = Field(default=None, max_length=64)
    rise: str | None = Field(default=None, max_length=64)
    stretch: StretchType | None = None
    size_chart: dict[str, SizeChartEntry] = Field(default_factory=dict)
    season_tags: list[str] = Field(default_factory=list)
    source: ProductSourceType = "link_jsonld"
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class ProductParseLinkRequest(BaseModel):
    url: HttpUrl


class ProductUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    brand: str | None = Field(default=None, max_length=120)
    category: str | None = Field(default=None, min_length=1, max_length=80)
    fabric: list[FabricComponent] | None = None
    fit: FitType | None = None
    neckline: str | None = Field(default=None, max_length=64)
    length: str | None = Field(default=None, max_length=64)
    rise: str | None = Field(default=None, max_length=64)
    stretch: StretchType | None = None
    season_tags: list[str] | None = None


class ProductSummary(ParsedProductPayload):
    id: str
    product_hash: str
    needs_user_confirmation: bool
    missing_fields: list[str] = Field(default_factory=list)
    cache_hit: bool = False
    updated_at: datetime
