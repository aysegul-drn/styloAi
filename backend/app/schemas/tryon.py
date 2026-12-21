import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

TRYON_DISCLAIMER_TR = (
    "Bu görsel yapay zekâ ile üretilmiş tahmini bir duruştur; "
    "gerçek beden ve kalıp uyumu için Beden Raporu esas alınmalıdır."
)

GarmentCategory = Literal["upper_body", "lower_body", "dresses"]

TryOnJobState = Literal[
    "queued",
    "preprocessing",
    "parsing_garment",
    "fitting",
    "postprocessing",
    "done",
    "failed",
    "cancelled",
]

TryOnReportReason = Literal["inappropriate", "distorted", "wrong_garment", "other"]


class TryOnCreateRequest(BaseModel):
    product_id: uuid.UUID
    body_photo_id: uuid.UUID | None = None
    garment_object_key: str | None = Field(default=None, max_length=255)


class TryOnJobResponse(BaseModel):
    job_id: str
    product_id: str | None = None
    body_photo_id: str
    product_hash: str
    garment_category: GarmentCategory
    status: TryOnJobState
    stage: TryOnJobState
    provider_name: str
    cached: bool = False
    disclaimer_tr: str = TRYON_DISCLAIMER_TR
    result_object_key: str | None = None
    result_presigned_url: str | None = None
    expires_in_seconds: int | None = None
    error_code: str | None = None
    cost_units: int = 0
    duration_ms: int | None = None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None


class TryOnReportRequest(BaseModel):
    reason: TryOnReportReason
    description: str | None = Field(default=None, max_length=300)


class TryOnReportResponse(BaseModel):
    report_id: str
    job_id: str
    reason: TryOnReportReason
    product_flagged_for_review: bool
    created_at: datetime
