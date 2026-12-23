"""F11-5 & F11-6: Zombie VTON job reaper, Dead Letter Queue (DLQ), and worker heartbeat."""

import asyncio
import logging
from contextlib import suppress
from datetime import UTC, datetime, timedelta

from redis.exceptions import RedisError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import settings
from app.core.redis_pool import get_redis_client, is_redis_configured
from app.db.session import AsyncSessionLocal
from app.models.tryon import TryOnDeadLetter, TryOnJob
from app.services.tryon.events import TryOnEventBus, TryOnProgressEvent, get_tryon_event_bus
from app.services.tryon.state_machine import transition_tryon_job_state
from app.services.tryon_quota import (
    TryOnQuotaService,
    get_tryon_quota_service,
    settle_job_quota_refund,
)

logger = logging.getLogger("styloai.vton_reaper")

ZOMBIE_ELIGIBLE_STATES: tuple[str, ...] = (
    "queued",
    "preprocessing",
    "parsing_garment",
    "fitting",
    "postprocessing",
)
WORKER_HEARTBEAT_KEY = "vton:worker:heartbeat"
_inmemory_worker_heartbeat: datetime | None = None


async def record_worker_heartbeat(now: datetime | None = None) -> None:
    """Publish worker liveness heartbeat to Redis (or in-memory store for local/test)."""
    global _inmemory_worker_heartbeat
    ts = (now or datetime.now(UTC)).astimezone(UTC)
    _inmemory_worker_heartbeat = ts
    if is_redis_configured():
        try:
            redis = get_redis_client()
            await redis.set(
                WORKER_HEARTBEAT_KEY,
                ts.isoformat(),
                ex=max(10, settings.worker_heartbeat_ttl_seconds),
            )
        except RedisError:
            logger.warning("Failed to write VTON worker heartbeat to Redis.")


async def is_worker_healthy() -> tuple[bool, str]:
    """Check whether the VTON worker is healthy for /health/ready."""
    if settings.tryon_queue_backend != "arq" or not is_redis_configured():
        return True, "ok (inprocess)"
    try:
        redis = get_redis_client()
        val = await redis.get(WORKER_HEARTBEAT_KEY)
        if val is not None:
            return True, "ok"
        return False, "missing_heartbeat"
    except RedisError:
        return False, "redis_error"


async def record_dead_letter_job(
    session: AsyncSession,
    *,
    job: TryOnJob,
    error_code: str,
    failure_reason: str,
    attempts: int = 1,
) -> TryOnDeadLetter:
    """Idempotently persist a failed/reaped VTON job into tryon_dead_letters (DLQ)."""
    existing = (
        await session.execute(select(TryOnDeadLetter).where(TryOnDeadLetter.job_id == job.id))
    ).scalar_one_or_none()
    if existing is not None:
        return existing

    dlq = TryOnDeadLetter(
        job_id=job.id,
        user_id=job.user_id,
        product_hash=job.product_hash,
        garment_category=job.garment_category,
        provider_name=job.provider_name,
        error_code=error_code[:64],
        failure_reason=failure_reason[:300],
        attempts=max(1, attempts),
    )
    session.add(dlq)
    return dlq


async def reap_zombie_tryon_jobs(
    *,
    session_maker: async_sessionmaker[AsyncSession] = AsyncSessionLocal,
    quota_service: TryOnQuotaService | None = None,
    event_bus: TryOnEventBus | None = None,
    stale_seconds: int | None = None,
    now: datetime | None = None,
) -> int:
    """Find VTON jobs stuck in non-terminal states > stale_seconds, fail, refund quota & DLQ."""
    resolved_stale = (
        settings.tryon_reaper_stale_seconds if stale_seconds is None else max(1, stale_seconds)
    )
    current_time = (now or datetime.now(UTC)).astimezone(UTC)
    cutoff = current_time - timedelta(seconds=resolved_stale)
    resolved_quota = quota_service or get_tryon_quota_service()
    resolved_bus = event_bus or get_tryon_event_bus()

    reaped_events: list[TryOnProgressEvent] = []
    async with session_maker() as session:
        stmt = select(TryOnJob).where(
            TryOnJob.status.in_(ZOMBIE_ELIGIBLE_STATES),
            TryOnJob.updated_at < cutoff,
        )
        zombies = (await session.execute(stmt)).scalars().all()
        if not zombies:
            return 0

        for job in zombies:
            previous_stage = job.stage
            updated_job = await transition_tryon_job_state(
                session,
                job_id=job.id,
                target_status="failed",
                error_code="ZOMBIE_JOB_REAPED",
            )
            updated_job.completed_at = current_time
            await settle_job_quota_refund(
                session,
                quota_service=resolved_quota,
                job_id=updated_job.id,
                user_id=updated_job.user_id,
                provider_name=updated_job.provider_name,
                reason_code="ZOMBIE_JOB_REAPED",
                job_created_at=updated_job.created_at,
            )
            await record_dead_letter_job(
                session,
                job=updated_job,
                error_code="ZOMBIE_JOB_REAPED",
                failure_reason=(
                    f"Job stuck in '{previous_stage}' for >{resolved_stale}s; "
                    "reaped and quota refunded."
                ),
            )
            reaped_events.append(
                TryOnProgressEvent(
                    job_id=str(updated_job.id),
                    event_type="failed",
                    status="failed",
                    stage="failed",
                    error_code="ZOMBIE_JOB_REAPED",
                )
            )

        await session.commit()

    for event in reaped_events:
        with suppress(Exception):
            await resolved_bus.publish(event)

    logger.warning("Reaped %d zombie VTON jobs and refunded quotas.", len(reaped_events))
    return len(reaped_events)


async def zombie_reaper_loop(stop_event: asyncio.Event) -> None:
    """Periodic background loop for in-process / API-hosted zombie job reaping."""
    interval = max(5, settings.tryon_reaper_interval_seconds)
    while not stop_event.is_set():
        with suppress(Exception):
            await reap_zombie_tryon_jobs()
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval)
        except TimeoutError:
            continue
