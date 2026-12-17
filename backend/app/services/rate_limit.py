import time
from typing import Protocol

from redis.asyncio import Redis

from app.core.config import settings
from app.core.errors import AppError


class RateLimiter(Protocol):
    async def check(self, key: str, *, limit: int, window_seconds: int) -> None: ...


class InMemoryRateLimiter:
    def __init__(self) -> None:
        self._buckets: dict[str, list[float]] = {}

    async def check(self, key: str, *, limit: int, window_seconds: int) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        timestamps = [ts for ts in self._buckets.get(key, []) if ts > cutoff]
        if len(timestamps) >= limit:
            self._buckets[key] = timestamps
            raise AppError(
                code="RATE_LIMITED",
                message="Çok fazla istek gönderildi, lütfen biraz sonra tekrar deneyin.",
                status_code=429,
            )
        timestamps.append(now)
        self._buckets[key] = timestamps

    def clear(self) -> None:
        self._buckets.clear()


class RedisRateLimiter:
    def __init__(self, redis_url: str) -> None:
        self._redis = Redis.from_url(redis_url, decode_responses=True)

    async def check(self, key: str, *, limit: int, window_seconds: int) -> None:
        redis_key = f"rl:{key}"
        async with self._redis.pipeline(transaction=True) as pipe:
            pipe.incr(redis_key)
            pipe.ttl(redis_key)
            count, ttl = await pipe.execute()
        if int(count) == 1 or int(ttl) < 0:
            await self._redis.expire(redis_key, window_seconds)
        if int(count) > limit:
            raise AppError(
                code="RATE_LIMITED",
                message="Çok fazla istek gönderildi, lütfen biraz sonra tekrar deneyin.",
                status_code=429,
            )


_memory_limiter = InMemoryRateLimiter()
_redis_limiter: RedisRateLimiter | None = None


def get_rate_limiter() -> RateLimiter:
    global _redis_limiter
    if settings.redis_url.startswith("memory://") or settings.app_env == "test":
        return _memory_limiter
    if _redis_limiter is None:
        _redis_limiter = RedisRateLimiter(settings.redis_url)
    return _redis_limiter
