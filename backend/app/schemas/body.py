from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.services.shape import BodyShapeType
from app.services.shape_thresholds import (
    CHEST_CM_MAX,
    CHEST_CM_MIN,
    HEIGHT_CM_MAX,
    HEIGHT_CM_MIN,
    HIP_CM_MAX,
    HIP_CM_MIN,
    INSEAM_CM_MAX,
    INSEAM_CM_MIN,
    SHOULDER_CM_MAX,
    SHOULDER_CM_MIN,
    WAIST_CM_MAX,
    WAIST_CM_MIN,
    WEIGHT_KG_MAX,
    WEIGHT_KG_MIN,
)

MeasurementUnitLiteral = Literal["cm", "in"]
BodyPhotoStatusLiteral = Literal["none", "ready", "consent_required"]


class BodyProfileUpsertRequest(BaseModel):
    height_cm: float = Field(ge=HEIGHT_CM_MIN, le=HEIGHT_CM_MAX)
    weight_kg: float = Field(ge=WEIGHT_KG_MIN, le=WEIGHT_KG_MAX)
    chest_cm: float = Field(ge=CHEST_CM_MIN, le=CHEST_CM_MAX)
    waist_cm: float = Field(ge=WAIST_CM_MIN, le=WAIST_CM_MAX)
    hip_cm: float = Field(ge=HIP_CM_MIN, le=HIP_CM_MAX)
    shoulder_cm: float | None = Field(default=None, ge=SHOULDER_CM_MIN, le=SHOULDER_CM_MAX)
    inseam_cm: float | None = Field(default=None, ge=INSEAM_CM_MIN, le=INSEAM_CM_MAX)
    units: MeasurementUnitLiteral = "cm"


class BodyProfileResponse(BaseModel):
    user_id: str
    height_cm: float
    weight_kg: float
    chest_cm: float
    waist_cm: float
    hip_cm: float
    shoulder_cm: float | None = None
    inseam_cm: float | None = None
    body_shape_type: BodyShapeType
    body_shape_label_tr: str
    units: MeasurementUnitLiteral
    updated_at: datetime


class BodyPhotoStatusResponse(BaseModel):
    has_photo: bool
    status: BodyPhotoStatusLiteral
    object_key: str | None = None
    presigned_url: str | None = None
    expires_in_seconds: int | None = None
    width: int | None = None
    height: int | None = None
    updated_at: datetime | None = None


class PrivateObjectAccessResponse(BaseModel):
    object_key: str
    presigned_url: str
    expires_in_seconds: int
