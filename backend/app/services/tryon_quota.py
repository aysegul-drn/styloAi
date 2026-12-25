"""F7-1 & F7-3: Atomic VTON quota, single-active-job concurrency lock, and cost_ledger refunds.

Guarantees:
- Configurable per-user daily (`N`) and monthly (`M`) VTON limits.
- Strictly 1 active VTON job per user at any instant (`409 TRYON_ALREADY_IN_PROGRESS`).
- Race-free `reserve -> commit | refund` via Redis Lua `EVAL` (production) or `asyncio.Lock`
  (local/test), paired with idempotent DB `quota_settled` + `cost_ledger` accounting.
"""

import asyncio
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal, Protocol

from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import AppError
from app.models.tryon import CostLedgerEntry, TryOnJob

LedgerEntryType = Literal["reserve", "commit", "refund", "cache_hit"]

_LUA_RESERVE_SCRIPT = """
local active_key = KEYS[1]
local day_key = KEYS[2]
local month_key = KEYS[3]

local daily_limit = tonumber(ARGV[1])
local monthly_limit = tonumber(ARGV[2])
local reservation_id = ARGV[3]
local active_ttl = tonumber(ARGV[4])
local day_ttl = tonumber(ARGV[5])
local month_ttl = tonumber(ARGV[6])

if redis.call('EXISTS', active_key) == 1 then
    local d = tonumber(redis.call('GET', day_key) or '0')
    local m = tonumber(redis.call('GET', month_key) or '0')
    return {-1, d, m}
end

local cur_day = tonumber(redis.call('GET', day_key) or '0')
local cur_month = tonumber(redis.call('GET', month_key) or '0')

if cur_day >= daily_limit then
    return {-2, cur_day, cur_month}
end

if cur_month >= monthly_limit then
    return {-3, cur_day, cur_month}
end

redis.call('SET', active_key, reservation_id, 'EX', active_ttl)
local new_day = redis.call('INCR', day_key)
if new_day == 1 then
    redis.call('EXPIRE', day_key, day_ttl)
end
local new_month = redis.call('INCR', month_key)
if new_month == 1 then
    redis.call('EXPIRE', month_key, month_ttl)
end

return {1, new_day, new_month}
"""

_LUA_COMMIT_SCRIPT = """
local active_key = KEYS[1]
local reservation_id = ARGV[1]
if redis.call('GET', active_key) == reservation_id then
    redis.call('DEL', active_key)
    return 1
end
return 0
"""

_LUA_REFUND_SCRIPT = """
local active_key = KEYS[1]
local day_key = KEYS[2]
local month_key = KEYS[3]
local refund_guard_key = KEYS[4]
local reservation_id = ARGV[1]
local guard_ttl = tonumber(ARGV[2])

if redis.call('EXISTS', refund_guard_key) == 1 then
    return 0
end
redis.call('SET', refund_guard_key, '1', 'EX', guard_ttl)

if redis.call('GET', active_key) == reservation_id then
    redis.call('DEL', active_key)
end

local cur_day = tonumber(redis.call('GET', day_key) or '0')
if cur_day > 0 then
    redis.call('DECR', day_key)
end

local cur_month = tonumber(redis.call('GET', month_key) or '0')
if cur_month > 0 then
    redis.call('DECR', month_key)
end

return 1
"""


@dataclass(frozen=True)
class QuotaReservation:
    user_id: uuid.UUID
    reservation_id: str
    day_bucket: str
    month_bucket: str
    daily_used: int
    monthly_used: int


def _period_buckets(now: datetime | None = None) -> tuple[str, str]:
    ts = (now or datetime.now(UTC)).astimezone(UTC)
    return ts.strftime("%Y%m%d"), ts.strftime("%Y%m")


def _raise_for_rejection_code(code: int, daily_limit: int, monthly_limit: int) -> None:
    if code == -1:
        raise AppError(
            code="TRYON_ALREADY_IN_PROGRESS",
            message=(
                "Şu anda devam eden bir sanal giydirme işleminiz bulunuyor. "
                "Lütfen tamamlanmasını bekleyin veya mevcut işlemi iptal edin."
            ),
            status_code=409,
        )
    if code == -2:
        raise AppError(
            code="TRYON_DAILY_QUOTA_EXCEEDED",
            message=(
                f"Günlük sanal giydirme kotanız ({daily_limit} hak) doldu. "
                "Yarın yeni haklarınızla tekrar deneyebilirsiniz."
            ),
            status_code=429,
        )
    raise AppError(
        code="TRYON_MONTHLY_QUOTA_EXCEEDED",
        message=(
            f"Aylık sanal giydirme kotanız ({monthly_limit} hak) doldu. "
            "Yeni dönemde tekrar deneyebilirsiniz."
        ),
        status_code=429,
    )


class TryOnQuotaService(Protocol):
    async def reserve(
        self,
        user_id: uuid.UUID,
        *,
        reservation_id: str,
        daily_limit: int | None = None,
        monthly_limit: int | None = None,
        now: datetime | None = None,
    ) -> QuotaReservation: ...

    async def commit(
        self,
        user_id: uuid.UUID,
        *,
        reservation_id: str,
    ) -> None: ...

    async def refund(
        self,
        user_id: uuid.UUID,
        *,
        reservation_id: str,
        now: datetime | None = None,
    ) -> bool: ...

    async def release_active_only(
        self,
        user_id: uuid.UUID,
        *,
        reservation_id: str,
    ) -> None: ...

    async def get_usage(
        self,
        user_id: uuid.UUID,
        *,
        now: datetime | None = None,
    ) -> tuple[int, int, str | None]: ...

    async def purge_user(self, user_id: uuid.UUID) -> int: ...


class InMemoryTryOnQuotaService:
    """In-process atomic quota and single-flight lock serialized via `asyncio.Lock`."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._active: dict[str, str] = {}
        self._daily: dict[tuple[str, str], int] = {}
        self._monthly: dict[tuple[str, str], int] = {}
        self._reservation_periods: dict[str, tuple[str, str]] = {}
        self._refunded: set[str] = set()

    async def reserve(
        self,
        user_id: uuid.UUID,
        *,
        reservation_id: str,
        daily_limit: int | None = None,
        monthly_limit: int | None = None,
        now: datetime | None = None,
    ) -> QuotaReservation:
        uid = str(user_id)
        d_limit = daily_limit if daily_limit is not None else settings.tryon_daily_limit
        m_limit = monthly_limit if monthly_limit is not None else settings.tryon_monthly_limit
        day_b, month_b = _period_buckets(now)

        async with self._lock:
            cur_day = self._daily.get((uid, day_b), 0)
            cur_month = self._monthly.get((uid, month_b), 0)

            if uid in self._active:
                _raise_for_rejection_code(-1, d_limit, m_limit)
            if cur_day >= d_limit:
                _raise_for_rejection_code(-2, d_limit, m_limit)
            if cur_month >= m_limit:
                _raise_for_rejection_code(-3, d_limit, m_limit)

            self._active[uid] = reservation_id
            new_day = cur_day + 1
            new_month = cur_month + 1
            self._daily[(uid, day_b)] = new_day
            self._monthly[(uid, month_b)] = new_month
            self._reservation_periods[reservation_id] = (day_b, month_b)

            return QuotaReservation(
                user_id=user_id,
                reservation_id=reservation_id,
                day_bucket=day_b,
                month_bucket=month_b,
                daily_used=new_day,
                monthly_used=new_month,
            )

    async def commit(self, user_id: uuid.UUID, *, reservation_id: str) -> None:
        uid = str(user_id)
        async with self._lock:
            if self._active.get(uid) == reservation_id:
                self._active.pop(uid, None)

    async def refund(
        self,
        user_id: uuid.UUID,
        *,
        reservation_id: str,
        now: datetime | None = None,
    ) -> bool:
        uid = str(user_id)
        async with self._lock:
            if reservation_id in self._refunded:
                return False
            self._refunded.add(reservation_id)

            if self._active.get(uid) == reservation_id:
                self._active.pop(uid, None)

            day_b, month_b = self._reservation_periods.get(
                reservation_id,
                _period_buckets(now),
            )
            cur_day = self._daily.get((uid, day_b), 0)
            if cur_day > 0:
                self._daily[(uid, day_b)] = cur_day - 1

            cur_month = self._monthly.get((uid, month_b), 0)
            if cur_month > 0:
                self._monthly[(uid, month_b)] = cur_month - 1
            return True

    async def release_active_only(self, user_id: uuid.UUID, *, reservation_id: str) -> None:
        await self.commit(user_id, reservation_id=reservation_id)

    async def get_usage(
        self,
        user_id: uuid.UUID,
        *,
        now: datetime | None = None,
    ) -> tuple[int, int, str | None]:
        uid = str(user_id)
        day_b, month_b = _period_buckets(now)
        async with self._lock:
            return (
                self._daily.get((uid, day_b), 0),
                self._monthly.get((uid, month_b), 0),
                self._active.get(uid),
            )

    async def purge_user(self, user_id: uuid.UUID) -> int:
        uid = str(user_id)
        removed = 0
        async with self._lock:
            if self._active.pop(uid, None) is not None:
                removed += 1
            day_keys = [k for k in self._daily if k[0] == uid]
            for k in day_keys:
                self._daily.pop(k, None)
                removed += 1
            month_keys = [k for k in self._monthly if k[0] == uid]
            for k in month_keys:
                self._monthly.pop(k, None)
                removed += 1
        return removed


class RedisLuaTryOnQuotaService:
    """Distributed atomic quota and active-job lock backed by single-roundtrip Redis Lua scripts."""

    def __init__(self, redis_url: str) -> None:
        self._redis = Redis.from_url(redis_url, decode_responses=True)

    @staticmethod
    def _keys(user_id: uuid.UUID, day_b: str, month_b: str) -> tuple[str, str, str]:
        uid = str(user_id)
        return (
            f"vton:quota:active:{uid}",
            f"vton:quota:day:{uid}:{day_b}",
            f"vton:quota:month:{uid}:{month_b}",
        )

    async def reserve(
        self,
        user_id: uuid.UUID,
        *,
        reservation_id: str,
        daily_limit: int | None = None,
        monthly_limit: int | None = None,
        now: datetime | None = None,
    ) -> QuotaReservation:
        d_limit = daily_limit if daily_limit is not None else settings.tryon_daily_limit
        m_limit = monthly_limit if monthly_limit is not None else settings.tryon_monthly_limit
        day_b, month_b = _period_buckets(now)
        active_k, day_k, month_k = self._keys(user_id, day_b, month_b)

        res = await self._redis.eval(  # type: ignore[misc]
            _LUA_RESERVE_SCRIPT,
            3,
            active_k,
            day_k,
            month_k,
            d_limit,
            m_limit,
            reservation_id,
            settings.tryon_active_lock_ttl_seconds,
            172_800,
            3_024_000,
        )
        status_code, d_val, m_val = int(res[0]), int(res[1]), int(res[2])
        if status_code < 0:
            _raise_for_rejection_code(status_code, d_limit, m_limit)

        return QuotaReservation(
            user_id=user_id,
            reservation_id=reservation_id,
            day_bucket=day_b,
            month_bucket=month_b,
            daily_used=d_val,
            monthly_used=m_val,
        )

    async def commit(self, user_id: uuid.UUID, *, reservation_id: str) -> None:
        day_b, month_b = _period_buckets()
        active_k, _, _ = self._keys(user_id, day_b, month_b)
        await self._redis.eval(_LUA_COMMIT_SCRIPT, 1, active_k, reservation_id)  # type: ignore[misc]

    async def refund(
        self,
        user_id: uuid.UUID,
        *,
        reservation_id: str,
        now: datetime | None = None,
    ) -> bool:
        day_b, month_b = _period_buckets(now)
        active_k, day_k, month_k = self._keys(user_id, day_b, month_b)
        guard_k = f"vton:quota:refunded:{reservation_id}"
        result = await self._redis.eval(  # type: ignore[misc]
            _LUA_REFUND_SCRIPT,
            4,
            active_k,
            day_k,
            month_k,
            guard_k,
            reservation_id,
            172_800,
        )
        return int(result) == 1

    async def release_active_only(self, user_id: uuid.UUID, *, reservation_id: str) -> None:
        await self.commit(user_id, reservation_id=reservation_id)

    async def get_usage(
        self,
        user_id: uuid.UUID,
        *,
        now: datetime | None = None,
    ) -> tuple[int, int, str | None]:
        day_b, month_b = _period_buckets(now)
        active_k, day_k, month_k = self._keys(user_id, day_b, month_b)
        d_raw, m_raw, active_raw = await self._redis.mget(day_k, month_k, active_k)
        return (
            int(d_raw or 0),
            int(m_raw or 0),
            str(active_raw) if active_raw is not None else None,
        )

    async def purge_user(self, user_id: uuid.UUID) -> int:
        uid = str(user_id)
        deleted = 0
        try:
            for pattern in (
                f"vton:quota:active:{uid}",
                f"vton:quota:day:{uid}:*",
                f"vton:quota:month:{uid}:*",
            ):
                keys = [k async for k in self._redis.scan_iter(match=pattern)]
                if keys:
                    deleted += int(await self._redis.delete(*keys))
        except RedisError:
            return 0
        return deleted


def record_cost_ledger_entry(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    job_id: uuid.UUID | None,
    entry_type: LedgerEntryType,
    delta_units: int,
    provider_name: str,
    provider_cost_units: int = 0,
    reason_code: str | None = None,
) -> CostLedgerEntry:
    entry = CostLedgerEntry(
        user_id=user_id,
        job_id=job_id,
        entry_type=entry_type,
        delta_units=delta_units,
        provider_cost_units=provider_cost_units,
        provider_name=provider_name,
        reason_code=reason_code,
    )
    session.add(entry)
    return entry


async def settle_job_quota_commit(
    session: AsyncSession,
    *,
    quota_service: TryOnQuotaService,
    job_id: uuid.UUID,
    user_id: uuid.UUID,
    provider_name: str,
    provider_cost_units: int,
) -> bool:
    """Atomically finalize quota reservation once when job succeeds."""
    res = await session.execute(
        update(TryOnJob)
        .where(TryOnJob.id == job_id, TryOnJob.quota_settled.is_(False))
        .values(quota_settled=True)
    )
    await quota_service.commit(user_id, reservation_id=str(job_id))
    if (res.rowcount or 0) == 0:
        return False

    record_cost_ledger_entry(
        session,
        user_id=user_id,
        job_id=job_id,
        entry_type="commit",
        delta_units=0,
        provider_cost_units=provider_cost_units,
        provider_name=provider_name,
        reason_code="JOB_COMPLETED",
    )
    await session.commit()
    return True


async def settle_job_quota_refund(
    session: AsyncSession,
    *,
    quota_service: TryOnQuotaService,
    job_id: uuid.UUID,
    user_id: uuid.UUID,
    provider_name: str,
    reason_code: str,
    job_created_at: datetime | None = None,
) -> bool:
    """Atomically refund reserved quota once on any failure, safety reject, or queued cancel."""
    res = await session.execute(
        update(TryOnJob)
        .where(TryOnJob.id == job_id, TryOnJob.quota_settled.is_(False))
        .values(quota_settled=True)
    )
    if (res.rowcount or 0) == 0:
        await quota_service.release_active_only(user_id, reservation_id=str(job_id))
        return False

    await quota_service.refund(
        user_id,
        reservation_id=str(job_id),
        now=job_created_at,
    )
    record_cost_ledger_entry(
        session,
        user_id=user_id,
        job_id=job_id,
        entry_type="refund",
        delta_units=-1,
        provider_cost_units=0,
        provider_name=provider_name,
        reason_code=reason_code,
    )
    await session.commit()
    return True


_memory_quota_service = InMemoryTryOnQuotaService()
_redis_quota_service: RedisLuaTryOnQuotaService | None = None


def get_tryon_quota_service() -> TryOnQuotaService:
    global _redis_quota_service
    if (
        settings.tryon_queue_backend == "inprocess"
        or settings.redis_url.startswith("memory://")
        or settings.app_env == "test"
    ):
        return _memory_quota_service
    if _redis_quota_service is None:
        _redis_quota_service = RedisLuaTryOnQuotaService(settings.redis_url)
    return _redis_quota_service
