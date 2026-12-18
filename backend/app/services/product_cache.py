import json
import time
from typing import Any, Protocol

from redis.asyncio import Redis

from app.core.config import settings


class ProductCache(Protocol):
    async def get(self, product_hash: str) -> dict[str, Any] | None: ...

    async def set(self, product_hash: str, payload: dict[str, Any], ttl_seconds: int) -> None: ...

    async def delete(self, product_hash: str) -> None: ...


class InMemoryProductCache:
    def __init__(self) -> None:
        self._store: dict[str, tuple[float, str]] = {}

    async def get(self, product_hash: str) -> dict[str, Any] | None:
        entry = self._store.get(product_hash)
        if entry is None:
            return None
        expires_at, raw = entry
        if time.monotonic() > expires_at:
            self._store.pop(product_hash, None)
            return None
        return dict(json.loads(raw))

    async def set(self, product_hash: str, payload: dict[str, Any], ttl_seconds: int) -> None:
        expires_at = time.monotonic() + ttl_seconds
        self._store[product_hash] = (expires_at, json.dumps(payload, default=str))

    async def delete(self, product_hash: str) -> None:
        self._store.pop(product_hash, None)

    def clear(self) -> None:
        self._store.clear()


class RedisProductCache:
    def __init__(self, redis_url: str) -> None:
        self._redis = Redis.from_url(redis_url, decode_responses=True)

    async def get(self, product_hash: str) -> dict[str, Any] | None:
        raw = await self._redis.get(f"product:{product_hash}")
        if raw is None:
            return None
        return dict(json.loads(raw))

    async def set(self, product_hash: str, payload: dict[str, Any], ttl_seconds: int) -> None:
        await self._redis.set(
            f"product:{product_hash}",
            json.dumps(payload, default=str),
            ex=ttl_seconds,
        )

    async def delete(self, product_hash: str) -> None:
        await self._redis.delete(f"product:{product_hash}")


_memory_cache = InMemoryProductCache()
_redis_cache: RedisProductCache | None = None


def get_product_cache() -> ProductCache:
    global _redis_cache
    if settings.redis_url.startswith("memory://") or settings.app_env == "test":
        return _memory_cache
    if _redis_cache is None:
        _redis_cache = RedisProductCache(settings.redis_url)
    return _redis_cache
