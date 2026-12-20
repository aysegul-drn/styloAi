from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.services.fit.categories import PreferredSizeScheme
from app.services.fit.fit_engine import RegionFitLabel


class FitReportRequest(BaseModel):
    product_id: str
    preferred_size_scheme: PreferredSizeScheme = "auto"


class RegionFitDetail(BaseModel):
    delta_cm: float
    label: RegionFitLabel


class FitWarningItem(BaseModel):
    code: str
    severity: Literal["info", "warning"]
    message_tr: str


class FitExplanation(BaseModel):
    why_it_fits: list[str] = Field(min_length=1, max_length=5)
    watch_outs: list[str] = Field(default_factory=list, max_length=5)
    size_advice: str = Field(min_length=1, max_length=500)


class FitReportResponse(BaseModel):
    report_id: str
    product_id: str
    product_hash: str
    profile_version: str
    recommended_size: str
    alternative_size: str | None = None
    alternative_reason_code: str | None = None
    is_estimated_chart: bool
    size_scheme: str
    score: int = Field(ge=0, le=100)
    region_fit: dict[str, RegionFitDetail]
    size_regions: dict[str, dict[str, RegionFitDetail]]
    size_scores: dict[str, int]
    warnings: list[FitWarningItem]
    explanation: FitExplanation
    explanation_source: Literal["llm", "fallback"]
    prompt_version: str
    cache_hit: bool
    created_at: datetime


class FitFeedbackRequest(BaseModel):
    fit_feedback: Literal["too_small", "ideal", "too_large"]
    region_note: str | None = Field(default=None, max_length=200)


class FitFeedbackResponse(BaseModel):
    id: str
    report_id: str
    fit_feedback: Literal["too_small", "ideal", "too_large"]
    region_note: str | None = None
    created_at: datetime
