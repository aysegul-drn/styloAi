from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

ConsentTypeLiteral = Literal[
    "kvkk_aydinlatma",
    "acik_riza_foto",
    "yurtdisi_aktarim_ai",
    "pazarlama",
]

OtpPurposeLiteral = Literal["phone_verify", "login_2fa"]


class ConsentInput(BaseModel):
    type: ConsentTypeLiteral
    version: str = Field(min_length=1, max_length=32, default="v1.0")
    granted: bool


class ConsentItem(BaseModel):
    type: ConsentTypeLiteral
    version: str
    active: bool
    granted_at: datetime
    revoked_at: datetime | None = None


class ConsentListResponse(BaseModel):
    consents: list[ConsentItem]


class ConsentUpdateRequest(BaseModel):
    type: ConsentTypeLiteral
    version: str = Field(min_length=1, max_length=32, default="v1.0")
    granted: bool


class AuthRegisterRequest(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    phone: str | None = None
    password: str = Field(min_length=8, max_length=128)
    birth_year: int | None = Field(default=None, ge=1900, le=2100)
    is_adult_confirmed: bool
    device_id: str = Field(default="android-default", min_length=1, max_length=128)
    consents: list[ConsentInput]


class AuthLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    device_id: str = Field(default="android-default", min_length=1, max_length=128)


class AuthRefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1)
    device_id: str | None = Field(default=None, max_length=128)


class AuthTokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class OtpSendRequest(BaseModel):
    target: str = Field(min_length=3, max_length=255)
    purpose: OtpPurposeLiteral = "phone_verify"


class OtpVerifyRequest(BaseModel):
    target: str = Field(min_length=3, max_length=255)
    code: str = Field(pattern=r"^\d{6}$")
    purpose: OtpPurposeLiteral = "phone_verify"


class PasswordForgotRequest(BaseModel):
    email: EmailStr


class PasswordResetRequest(BaseModel):
    email: EmailStr
    code: str = Field(pattern=r"^\d{6}$")
    new_password: str = Field(min_length=8, max_length=128)


class GenericMessageResponse(BaseModel):
    message: str


class BodyMeasurements(BaseModel):
    height_cm: float | None = None
    weight_kg: float | None = None
    chest_cm: float | None = None
    waist_cm: float | None = None
    hip_cm: float | None = None
    shoulder_cm: float | None = None


class UserProfile(BaseModel):
    id: str
    first_name: str
    last_name: str
    email: EmailStr
    birth_year: int | None = None
    is_adult_confirmed: bool
    phone_verified: bool
    measurements: BodyMeasurements | None = None
