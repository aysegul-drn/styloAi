"""F13-3: Zero-PII log filter and Sentry-compatible `before_send` event scrubber.

Guarantees that raw e-mails, phone numbers, passwords, JWT/Bearer tokens, user body
measurements (`height_cm`, `weight_kg`, `chest_cm`, `waist_cm`, `hip_cm`, `shoulder_cm`,
`inseam_cm`), raw image bytes / base64 data URIs, and presigned S3/R2 URLs never appear
in application logs or crash/error telemetry payloads.
"""

import logging
import re
import uuid
from datetime import UTC, datetime
from typing import Any

_JWT_RE = re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")
_BEARER_RE = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{8,}")
_DATA_IMAGE_URI_RE = re.compile(r"data:image/[A-Za-z0-9.+-]+;base64,[A-Za-z0-9+/=\s]{12,}")
_PRESIGNED_URL_RE = re.compile(
    r"https?://[^\s\"'<>]*(?:X-Amz-Signature|X-Amz-Credential|X-Stylo-Signature|"
    r"/u/[0-9a-fA-F-]{8,}/|/tryon/[0-9a-fA-F-]{8,}/)[^\s\"'<>]*",
    re.IGNORECASE,
)
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(
    r"(?<!\w)(?:\+90|0090|0)\s*5\d{2}[\s.-]?\d{3}[\s.-]?\d{2}[\s.-]?\d{2}(?!\w)"
    r"|(?<!\w)\+[1-9]\d{9,14}(?!\w)"
)
_MEASUREMENT_INLINE_RE = re.compile(
    r"(?i)\b(height_cm|weight_kg|chest_cm|waist_cm|hip_cm|shoulder_cm|inseam_cm)"
    r"(\s*[:=]\s*)(['\"]?\d+(?:\.\d+)?['\"]?)"
)
_PASSWORD_INLINE_RE = re.compile(
    r"(?i)\b(password|new_password|password_hash|phone_enc|access_token|refresh_token)"
    r"(\s*[:=]\s*)(['\"]?[^\s,'\"}\]]+['\"]?)"
)
_BINARY_MAGIC_RE = re.compile(r"(?:RIFF.{0,16}WEBP|\\xff\\xd8\\xff|\\x89PNG)")

SENSITIVE_DICT_KEYS: frozenset[str] = frozenset(
    {
        "email",
        "phone",
        "phone_enc",
        "password",
        "new_password",
        "password_hash",
        "access_token",
        "refresh_token",
        "authorization",
        "cookie",
        "set-cookie",
        "code",
        "otp",
        "height_cm",
        "weight_kg",
        "chest_cm",
        "waist_cm",
        "hip_cm",
        "shoulder_cm",
        "inseam_cm",
        "presigned_url",
        "result_presigned_url",
        "tryon_presigned_url",
        "tryon_preview_url",
        "person_image_bytes",
        "garment_image_bytes",
        "webp_bytes",
    }
)


def scrub_pii_text(value: str) -> str:
    if not value:
        return value
    cleaned = _DATA_IMAGE_URI_RE.sub("[REDACTED_IMAGE_DATA_URI]", value)
    cleaned = _PRESIGNED_URL_RE.sub("[REDACTED_PRESIGNED_URL]", cleaned)
    cleaned = _BEARER_RE.sub("Bearer [REDACTED_TOKEN]", cleaned)
    cleaned = _JWT_RE.sub("[REDACTED_JWT]", cleaned)
    cleaned = _MEASUREMENT_INLINE_RE.sub(r"\1\2[REDACTED_MEASUREMENT]", cleaned)
    cleaned = _PASSWORD_INLINE_RE.sub(r"\1\2[REDACTED_SECRET]", cleaned)
    cleaned = _EMAIL_RE.sub("[REDACTED_EMAIL]", cleaned)
    cleaned = _PHONE_RE.sub("[REDACTED_PHONE]", cleaned)
    cleaned = _BINARY_MAGIC_RE.sub("[REDACTED_IMAGE_BYTES]", cleaned)
    return cleaned


def scrub_pii_value(value: Any) -> Any:
    if isinstance(value, (bytes, bytearray, memoryview)):
        return f"[REDACTED_BYTES len={len(value)}]"
    if isinstance(value, str):
        return scrub_pii_text(value)
    if isinstance(value, dict):
        sanitized: dict[str, Any] = {}
        for k, v in value.items():
            key_str = str(k)
            if key_str.lower() in SENSITIVE_DICT_KEYS:
                sanitized[key_str] = "[REDACTED]"
            else:
                sanitized[key_str] = scrub_pii_value(v)
        return sanitized
    if isinstance(value, (list, tuple, set)):
        seq = [scrub_pii_value(item) for item in value]
        return tuple(seq) if isinstance(value, tuple) else seq
    return value


def sentry_before_send(
    event: dict[str, Any],
    _hint: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Sentry SDK compatible `before_send` hook scrubbing all PII from crash/error events."""
    scrubbed = scrub_pii_value(event)
    assert isinstance(scrubbed, dict)
    # Explicitly drop `user.email`, `user.ip_address`, `user.username` if any integration added them
    if isinstance(scrubbed.get("user"), dict):
        user_ctx = dict(scrubbed["user"])
        for pii_field in ("email", "ip_address", "username", "phone"):
            user_ctx.pop(pii_field, None)
        scrubbed["user"] = user_ctx
    return scrubbed


class ZeroPiiLogFilter(logging.Filter):
    """In-place Python logging Filter ensuring zero PII reaches stdout/file/log collectors."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            rendered = record.getMessage()
            record.msg = scrub_pii_text(rendered)
            record.args = ()
        except Exception:
            record.msg = scrub_pii_text(str(record.msg))
            record.args = ()
        return True


class SanitizedTelemetryBuffer:
    """In-memory ring buffer storing sanitized Sentry-format error events for observability."""

    def __init__(self, max_events: int = 100) -> None:
        self._max_events = max_events
        self._events: list[dict[str, Any]] = []

    def capture_exception(
        self,
        exc: BaseException,
        *,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        raw_event: dict[str, Any] = {
            "event_id": uuid.uuid4().hex,
            "timestamp": datetime.now(UTC).isoformat(),
            "level": "error",
            "exception": {
                "type": type(exc).__name__,
                "value": str(exc),
            },
            "contexts": context or {},
        }
        sanitized = sentry_before_send(raw_event)
        self._events.append(sanitized)
        if len(self._events) > self._max_events:
            self._events.pop(0)
        return sanitized

    def list_events(self) -> list[dict[str, Any]]:
        return list(self._events)

    def clear(self) -> None:
        self._events.clear()


_telemetry_buffer = SanitizedTelemetryBuffer()
_installed_filter = ZeroPiiLogFilter()


def get_telemetry_buffer() -> SanitizedTelemetryBuffer:
    return _telemetry_buffer


def capture_sanitized_exception(
    exc: BaseException,
    *,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return _telemetry_buffer.capture_exception(exc, context=context)


def install_zero_pii_logging() -> None:
    for logger_name in ("", "app", "uvicorn", "uvicorn.error", "uvicorn.access"):
        target_logger = logging.getLogger(logger_name)
        if _installed_filter not in target_logger.filters:
            target_logger.addFilter(_installed_filter)
