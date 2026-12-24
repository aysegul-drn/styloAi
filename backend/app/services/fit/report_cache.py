"""F5-5: Multi-layer fit report cache (InMemory for test/dev, Redis 7-day TTL for prod)."""

import json
import time
import uuid
from typing import Any, Protocol

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import settings

FIT_REPORT_CACHE_TTL_SECONDS = 7 * 86400


class FitReportCache(Protocol):
    async def get(self, cache_key: str) -> dict[str, Any] | None: ...

    async def set(self, cache_key: str, payload: dict[str, Any], ttl_seconds: int) -> None: ...

    async def delete(self, cache_key: str) -> None: ...

    async def invalidate_user(self, user_id: uuid.UUID) -> int: ...


class InMemoryFitReportCache:
    def __init__(self) -> None:
        self._store: dict[str, tuple[float, str]] = {}

    async def get(self, cache_key: str) -> dict[str, Any] | None:
        entry = self._store.get(cache_key)
        if entry is None:
            return None
        expires_at, raw = entry
        if time.monotonic() > expires_at:
            self._store.pop(cache_key, None)
            return None
        return dict(json.loads(raw))

    async def set(self, cache_key: str, payload: dict[str, Any], ttl_seconds: int) -> None:
        expires_at = time.monotonic() + ttl_seconds
        self._store[cache_key] = (expires_at, json.dumps(payload, default=str))

    async def delete(self, cache_key: str) -> None:
        self._store.pop(cache_key, None)

    async def invalidate_user(self, user_id: uuid.UUID) -> int:
        prefix = f"{user_id}:"
        matching = [k for k in self._store if k.startswith(prefix)]
        for key in matching:
            self._store.pop(key, None)
        return len(matching)

    def clear(self) -> None:
        self._store.clear()


class RedisFitReportCache:
    def __init__(self, redis_url: str) -> None:
        self._redis = Redis.from_url(redis_url, decode_responses=True)

    async def get(self, cache_key: str) -> dict[str, Any] | None:
        raw = await self._redis.get(f"fit_report:{cache_key}")
        if raw is None:
            return None
        return dict(json.loads(raw))

    async def set(self, cache_key: str, payload: dict[str, Any], ttl_seconds: int) -> None:
        await self._redis.set(
            f"fit_report:{cache_key}",
            json.dumps(payload, default=str),
            ex=ttl_seconds,
        )

    async def delete(self, cache_key: str) -> None:
        await self._redis.delete(f"fit_report:{cache_key}")

    async def invalidate_user(self, user_id: uuid.UUID) -> int:
        deleted = 0
        try:
            keys = [k async for k in self._redis.scan_iter(match=f"fit_report:{user_id}:*")]
            if keys:
                deleted += int(await self._redis.delete(*keys))
        except RedisError:
            return 0
        return deleted


_memory_cache = InMemoryFitReportCache()
_redis_cache: RedisFitReportCache | None = None


def get_fit_report_cache() -> FitReportCache:
    global _redis_cache
    if settings.redis_url.startswith("memory://") or settings.app_env == "test":
        return _memory_cache
    if _redis_cache is None:
        _redis_cache = RedisFitReportCache(settings.redis_url)
    return _redis_cache
