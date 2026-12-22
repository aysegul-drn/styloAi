"""7-day cache for outfit recommendations keyed by (product_hash, occasion)."""

import json
import time
from typing import Any, Protocol

from redis.asyncio import Redis

from app.core.config import settings

OUTFIT_CACHE_TTL_SECONDS = settings.outfit_cache_ttl_seconds


class OutfitCache(Protocol):
    async def get(self, product_hash: str, occasion: str) -> dict[str, Any] | None: ...

    async def set(
        self,
        product_hash: str,
        occasion: str,
        payload: dict[str, Any],
        ttl_seconds: int = OUTFIT_CACHE_TTL_SECONDS,
    ) -> None: ...


class InMemoryOutfitCache:
    def __init__(self) -> None:
        self._store: dict[str, tuple[float, str]] = {}

    @staticmethod
    def _key(product_hash: str, occasion: str) -> str:
        return f"outfit:{product_hash}:{occasion}"

    async def get(self, product_hash: str, occasion: str) -> dict[str, Any] | None:
        key = self._key(product_hash, occasion)
        entry = self._store.get(key)
        if entry is None:
            return None
        expires_at, raw = entry
        if time.monotonic() > expires_at:
            self._store.pop(key, None)
            return None
        return dict(json.loads(raw))

    async def set(
        self,
        product_hash: str,
        occasion: str,
        payload: dict[str, Any],
        ttl_seconds: int = OUTFIT_CACHE_TTL_SECONDS,
    ) -> None:
        key = self._key(product_hash, occasion)
        self._store[key] = (time.monotonic() + ttl_seconds, json.dumps(payload, default=str))

    def clear(self) -> None:
        self._store.clear()


class RedisOutfitCache:
    def __init__(self, redis_url: str) -> None:
        self._redis = Redis.from_url(redis_url, decode_responses=True)

    @staticmethod
    def _key(product_hash: str, occasion: str) -> str:
        return f"outfit:{product_hash}:{occasion}"

    async def get(self, product_hash: str, occasion: str) -> dict[str, Any] | None:
        raw = await self._redis.get(self._key(product_hash, occasion))
        if raw is None:
            return None
        return dict(json.loads(raw))

    async def set(
        self,
        product_hash: str,
        occasion: str,
        payload: dict[str, Any],
        ttl_seconds: int = OUTFIT_CACHE_TTL_SECONDS,
    ) -> None:
        await self._redis.set(
            self._key(product_hash, occasion),
            json.dumps(payload, default=str),
            ex=ttl_seconds,
        )


_memory_cache = InMemoryOutfitCache()
_redis_cache: RedisOutfitCache | None = None


def get_outfit_cache() -> OutfitCache:
    global _redis_cache
    if settings.redis_url.startswith("memory://") or settings.app_env == "test":
        return _memory_cache
    if _redis_cache is None:
        _redis_cache = RedisOutfitCache(settings.redis_url)
    return _redis_cache
