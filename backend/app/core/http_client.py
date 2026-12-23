"""F11-3: Shared singleton httpx.AsyncClient with connection pooling and keep-alive."""

import httpx

from app.core.config import settings

_shared_client: httpx.AsyncClient | None = None


def _build_client() -> httpx.AsyncClient:
    limits = httpx.Limits(
        max_connections=settings.http_client_max_connections,
        max_keepalive_connections=settings.http_client_max_keepalive_connections,
        keepalive_expiry=settings.http_client_keepalive_expiry_seconds,
    )
    return httpx.AsyncClient(
        limits=limits,
        timeout=httpx.Timeout(15.0, connect=5.0),
    )


def get_http_client() -> httpx.AsyncClient:
    """Return the shared AsyncClient instance (lazy-created if outside FastAPI lifespan)."""
    global _shared_client
    if _shared_client is None or _shared_client.is_closed:
        _shared_client = _build_client()
    return _shared_client


async def close_http_client() -> None:
    """Gracefully close the shared AsyncClient on application shutdown."""
    global _shared_client
    if _shared_client is not None and not _shared_client.is_closed:
        await _shared_client.aclose()
    _shared_client = None
