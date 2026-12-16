import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hmac_digest
from app.models.auth import AuditLog

FORBIDDEN_PII_KEYS: frozenset[str] = frozenset(
    {
        "email",
        "phone",
        "phone_enc",
        "password",
        "new_password",
        "first_name",
        "last_name",
        "code",
        "otp",
        "access_token",
        "refresh_token",
        "ip",
    }
)


def _sanitize_metadata(metadata: dict[str, Any] | None) -> dict[str, Any] | None:
    if not metadata:
        return None
    return {k: v for k, v in metadata.items() if k.lower() not in FORBIDDEN_PII_KEYS}


def record_audit_event(
    session: AsyncSession,
    *,
    event_type: str,
    user_id: uuid.UUID | None = None,
    client_ip: str | None = None,
    request_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> AuditLog:
    actor_hash = hmac_digest("actor", str(user_id)) if user_id is not None else None
    ip_hash = hmac_digest("ip", client_ip) if client_ip else None
    entry = AuditLog(
        actor_hash=actor_hash,
        event_type=event_type,
        ip_hash=ip_hash,
        request_id=request_id,
        metadata_json=_sanitize_metadata(metadata),
    )
    session.add(entry)
    return entry
