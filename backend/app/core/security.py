import base64
import hashlib
import hmac
import re
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from cryptography.fernet import Fernet
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import settings
from app.core.errors import AppError

_password_hasher = PasswordHasher()
DUMMY_PASSWORD_HASH: str = _password_hasher.hash("DummyAntiEnumeration#2026!")

_PHONE_CLEAN_RE = re.compile(r"[\s\-\(\)]")
_PHONE_VALID_RE = re.compile(r"^\+?[1-9]\d{9,14}$")
_SPECIAL_CHARS_RE = re.compile(r"[^A-Za-z0-9]")


def as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def validate_password_strength(password: str) -> None:
    if len(password) < 8 or len(password) > 128:
        raise AppError(
            code="WEAK_PASSWORD",
            message="Şifre en az 8, en fazla 128 karakter olmalıdır.",
            status_code=422,
        )
    has_upper = any(ch.isupper() for ch in password)
    has_lower = any(ch.islower() for ch in password)
    has_digit = any(ch.isdigit() for ch in password)
    has_special = bool(_SPECIAL_CHARS_RE.search(password))
    if not (has_upper and has_lower and has_digit and has_special):
        raise AppError(
            code="WEAK_PASSWORD",
            message=(
                "Şifre en az bir büyük harf, bir küçük harf, bir rakam "
                "ve bir özel karakter içermelidir."
            ),
            status_code=422,
        )


def normalize_email(email: str) -> str:
    return email.strip().lower()


def normalize_phone(phone: str) -> str:
    cleaned = _PHONE_CLEAN_RE.sub("", phone.strip())
    if cleaned.startswith("0") and len(cleaned) == 11:
        cleaned = "+90" + cleaned[1:]
    elif not cleaned.startswith("+") and len(cleaned) == 10:
        cleaned = "+90" + cleaned
    if not _PHONE_VALID_RE.match(cleaned):
        raise AppError(
            code="INVALID_PHONE",
            message="Geçerli bir telefon numarası girin (örn. +905551112233).",
            status_code=422,
        )
    return cleaned if cleaned.startswith("+") else f"+{cleaned}"


def normalize_otp_target(target: str) -> str:
    stripped = target.strip()
    if "@" in stripped:
        return normalize_email(stripped)
    return normalize_phone(stripped)


def _get_fernet() -> Fernet:
    raw_key = settings.phone_encryption_key.strip()
    if raw_key:
        return Fernet(raw_key.encode("utf-8"))
    if settings.app_env == "production":
        raise RuntimeError("PHONE_ENCRYPTION_KEY must be configured in production.")
    derived = base64.urlsafe_b64encode(
        hashlib.sha256(settings.pii_hmac_secret.encode("utf-8")).digest()
    )
    return Fernet(derived)


def encrypt_phone(normalized_phone: str) -> str:
    return _get_fernet().encrypt(normalized_phone.encode("utf-8")).decode("utf-8")


def decrypt_phone(phone_enc: str) -> str:
    return _get_fernet().decrypt(phone_enc.encode("utf-8")).decode("utf-8")


def hmac_digest(namespace: str, value: str) -> str:
    secret = settings.pii_hmac_secret.encode("utf-8")
    msg = f"{namespace}:{value}".encode()
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()


def create_access_token(user_id: uuid.UUID) -> tuple[str, int]:
    now = datetime.now(UTC)
    expires_in = settings.access_token_expire_minutes * 60
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "typ": "access",
        "jti": uuid.uuid4().hex,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=expires_in)).timestamp()),
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, expires_in


def create_refresh_token(
    user_id: uuid.UUID,
    family_id: uuid.UUID,
) -> tuple[str, str, datetime]:
    now = datetime.now(UTC)
    expires_at = now + timedelta(days=settings.refresh_token_expire_days)
    jti = uuid.uuid4().hex
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "typ": "refresh",
        "jti": jti,
        "fam": str(family_id),
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, jti, expires_at


def decode_jwt_token(token: str, *, expected_type: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "typ", "jti", "exp"]},
        )
    except jwt.ExpiredSignatureError as exc:
        code = "REFRESH_TOKEN_EXPIRED" if expected_type == "refresh" else "TOKEN_EXPIRED"
        raise AppError(
            code=code,
            message="Oturum süresi doldu, lütfen tekrar giriş yapın.",
            status_code=401,
        ) from exc
    except jwt.PyJWTError as exc:
        code = "INVALID_REFRESH_TOKEN" if expected_type == "refresh" else "UNAUTHORIZED"
        raise AppError(
            code=code,
            message="Oturum doğrulaması başarısız.",
            status_code=401,
        ) from exc

    if payload.get("typ") != expected_type:
        raise AppError(
            code="INVALID_TOKEN_TYPE",
            message="Geçersiz oturum anahtarı tipi.",
            status_code=401,
        )
    return payload


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=63072000; includeSubDomains"
        )
        if request.url.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response
