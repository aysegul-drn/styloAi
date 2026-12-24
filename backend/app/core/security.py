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
from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import settings
from app.core.errors import AppError
from app.core.request_id import REQUEST_ID_HEADER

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


def get_phone_multi_fernet(
    *,
    primary_key: str | None = None,
    legacy_keys_csv: str | None = None,
) -> MultiFernet:
    """F13-4: Build MultiFernet with active primary key first and legacy keys for decrypt/rotate."""
    raw_primary = (
        primary_key if primary_key is not None else settings.phone_encryption_key
    ).strip()
    raw_legacy = (
        legacy_keys_csv
        if legacy_keys_csv is not None
        else settings.phone_encryption_legacy_keys
    ).strip()

    key_strings: list[str] = []
    if raw_primary:
        for part in raw_primary.split(","):
            cleaned = part.strip()
            if cleaned and cleaned not in key_strings:
                key_strings.append(cleaned)
    else:
        if settings.app_env == "production":
            raise RuntimeError("PHONE_ENCRYPTION_KEY must be configured in production.")
        derived = base64.urlsafe_b64encode(
            hashlib.sha256(settings.pii_hmac_secret.encode("utf-8")).digest()
        ).decode("ascii")
        key_strings.append(derived)

    if raw_legacy:
        for part in raw_legacy.split(","):
            cleaned = part.strip()
            if cleaned and cleaned not in key_strings:
                key_strings.append(cleaned)

    fernets = [Fernet(k.encode("utf-8")) for k in key_strings]
    return MultiFernet(fernets)


def encrypt_phone(normalized_phone: str) -> str:
    return get_phone_multi_fernet().encrypt(normalized_phone.encode("utf-8")).decode("utf-8")


def decrypt_phone(phone_enc: str) -> str:
    try:
        return get_phone_multi_fernet().decrypt(phone_enc.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise AppError(
            code="PHONE_DECRYPTION_FAILED",
            message="Şifreli iletişim verisi doğrulanamadı.",
            status_code=500,
        ) from exc


def rotate_phone_ciphertext(
    phone_enc: str,
    *,
    multi_fernet: MultiFernet | None = None,
) -> str:
    """F13-4: Re-encrypt a legacy Fernet token under the active primary key without logging PII."""
    mf = multi_fernet or get_phone_multi_fernet()
    return mf.rotate(phone_enc.encode("utf-8")).decode("utf-8")


def hmac_digest(namespace: str, value: str) -> str:
    secret = settings.pii_hmac_secret.encode("utf-8")
    msg = f"{namespace}:{value}".encode()
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()


def get_jwt_keyring() -> dict[str, str]:
    """F13-4: Active signing key (`jwt_active_kid`) and legacy verification keys."""
    active_kid = settings.jwt_active_kid.strip() or "k1"
    keyring: dict[str, str] = {active_kid: settings.jwt_secret_key}
    raw_prev = settings.jwt_previous_keys.strip()
    if raw_prev:
        for item in raw_prev.split(","):
            entry = item.strip()
            if not entry or ":" not in entry:
                continue
            kid_part, secret_part = entry.split(":", 1)
            kid_clean = kid_part.strip()
            secret_clean = secret_part.strip()
            if kid_clean and secret_clean and kid_clean not in keyring:
                keyring[kid_clean] = secret_clean
    return keyring


def create_access_token(
    user_id: uuid.UUID,
    *,
    kid: str | None = None,
) -> tuple[str, int]:
    now = datetime.now(UTC)
    expires_in = settings.access_token_expire_minutes * 60
    keyring = get_jwt_keyring()
    effective_kid = (kid or settings.jwt_active_kid).strip() or "k1"
    signing_secret = keyring.get(effective_kid, settings.jwt_secret_key)

    payload: dict[str, Any] = {
        "sub": str(user_id),
        "typ": "access",
        "jti": uuid.uuid4().hex,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=expires_in)).timestamp()),
    }
    token = jwt.encode(
        payload,
        signing_secret,
        algorithm=settings.jwt_algorithm,
        headers={"kid": effective_kid},
    )
    return token, expires_in


def create_refresh_token(
    user_id: uuid.UUID,
    family_id: uuid.UUID,
    *,
    kid: str | None = None,
) -> tuple[str, str, datetime]:
    now = datetime.now(UTC)
    expires_at = now + timedelta(days=settings.refresh_token_expire_days)
    jti = uuid.uuid4().hex
    keyring = get_jwt_keyring()
    effective_kid = (kid or settings.jwt_active_kid).strip() or "k1"
    signing_secret = keyring.get(effective_kid, settings.jwt_secret_key)

    payload: dict[str, Any] = {
        "sub": str(user_id),
        "typ": "refresh",
        "jti": jti,
        "fam": str(family_id),
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(
        payload,
        signing_secret,
        algorithm=settings.jwt_algorithm,
        headers={"kid": effective_kid},
    )
    return token, jti, expires_at


def decode_jwt_token(token: str, *, expected_type: str) -> dict[str, Any]:
    invalid_code = "INVALID_REFRESH_TOKEN" if expected_type == "refresh" else "UNAUTHORIZED"
    try:
        header = jwt.get_unverified_header(token)
    except jwt.PyJWTError as exc:
        raise AppError(
            code=invalid_code,
            message="Oturum doğrulaması başarısız.",
            status_code=401,
        ) from exc

    keyring = get_jwt_keyring()
    token_kid = header.get("kid")
    if token_kid is not None:
        verification_secret = keyring.get(str(token_kid))
        if verification_secret is None:
            raise AppError(
                code=invalid_code,
                message="Oturum doğrulaması başarısız.",
                status_code=401,
            )
    else:
        verification_secret = settings.jwt_secret_key

    try:
        payload = jwt.decode(
            token,
            verification_secret,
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
        raise AppError(
            code=invalid_code,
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


class JsonBodySizeLimitMiddleware:
    """F13-2: Streaming ASGI guard rejecting oversized JSON bodies with 413 PAYLOAD_TOO_LARGE."""

    def __init__(self, app: ASGIApp, max_bytes: int | None = None) -> None:
        self._app = app
        self._explicit_max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return

        headers = {k.lower(): v for k, v in scope.get("headers", [])}
        content_type = headers.get(b"content-type", b"").decode("latin-1", errors="ignore").lower()
        if "application/json" not in content_type:
            await self._app(scope, receive, send)
            return

        max_limit = (
            self._explicit_max_bytes
            if self._explicit_max_bytes is not None
            else settings.max_json_body_bytes
        )
        raw_req_id = headers.get(b"x-request-id", b"").decode("latin-1", errors="ignore").strip()
        req_id = raw_req_id or f"req_{uuid.uuid4().hex[:20]}"

        content_length_raw = (
            headers.get(b"content-length", b"").decode("latin-1", errors="ignore").strip()
        )
        if content_length_raw.isdigit() and int(content_length_raw) > max_limit:
            await self._send_413(scope, receive, send, req_id)
            return

        accumulated = bytearray()
        more_body = True
        while more_body:
            message = await receive()
            if message["type"] != "http.request":
                if message["type"] == "http.disconnect":
                    return
                continue
            chunk = message.get("body", b"")
            if len(accumulated) + len(chunk) > max_limit:
                await self._send_413(scope, receive, send, req_id)
                return
            accumulated.extend(chunk)
            more_body = bool(message.get("more_body", False))

        body_bytes = bytes(accumulated)
        delivered = False

        async def replay_receive() -> Message:
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type": "http.request", "body": body_bytes, "more_body": False}
            return {"type": "http.disconnect"}

        await self._app(scope, replay_receive, send)

    @staticmethod
    async def _send_413(scope: Scope, receive: Receive, send: Send, request_id: str) -> None:
        resp = JSONResponse(
            status_code=413,
            content={
                "error": {
                    "code": "PAYLOAD_TOO_LARGE",
                    "message": "Gönderilen JSON gövdesi izin verilen boyut sınırını aşıyor.",
                    "request_id": request_id,
                }
            },
            headers={
                REQUEST_ID_HEADER: request_id,
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "no-store",
            },
        )
        await resp(scope, receive, send)
