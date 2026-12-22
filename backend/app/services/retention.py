"""12-month inactivity retention job automatically purging stale user body photos."""

import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.models.auth import User
from app.models.body import BodyPhoto
from app.models.tryon import TryOnJob
from app.services.audit import record_audit_event
from app.services.storage import (
    ObjectStorage,
    PhotoArtifactCache,
    get_object_storage,
    get_photo_cache,
    purge_user_photo_and_derivatives,
)


async def purge_inactive_user_photos(
    session: AsyncSession,
    *,
    storage: ObjectStorage,
    cache: PhotoArtifactCache,
    now: datetime | None = None,
    inactive_days: int | None = None,
) -> int:
    """Purge body photos (and derivatives/cache) for users inactive for >= 12 months (365 days)."""
    ref_now = now or datetime.now(UTC)
    days = inactive_days if inactive_days is not None else settings.photo_retention_inactive_days
    cutoff = ref_now - timedelta(days=days)

    last_seen_expr = func.coalesce(User.last_login_at, User.created_at)
    stmt = (
        select(BodyPhoto.user_id)
        .join(User, User.id == BodyPhoto.user_id)
        .where(last_seen_expr <= cutoff)
    )
    stale_user_ids = list((await session.execute(stmt)).scalars().all())
    if not stale_user_ids:
        return 0

    for uid in stale_user_ids:
        await purge_user_photo_and_derivatives(
            session,
            user_id=uid,
            storage=storage,
            cache=cache,
        )
        record_audit_event(
            session,
            event_type="body_photo_retention_purged",
            user_id=uid,
            metadata={"inactive_days_threshold": days},
        )

    await session.commit()
    return len(stale_user_ids)


async def purge_expired_tryon_artifacts(
    session: AsyncSession,
    *,
    storage: ObjectStorage,
    now: datetime | None = None,
    ttl_days: int | None = None,
) -> int:
    """F7-5: Purge VTON result objects older than 30 days TTL from private storage."""
    ref_now = now or datetime.now(UTC)
    days = ttl_days if ttl_days is not None else settings.tryon_result_ttl_days
    cutoff = ref_now - timedelta(days=days)

    age_anchor = func.coalesce(TryOnJob.completed_at, TryOnJob.created_at)
    stmt = select(TryOnJob).where(
        TryOnJob.result_object_key.is_not(None),
        age_anchor <= cutoff,
    )
    expired_jobs = list((await session.execute(stmt)).scalars().all())
    if not expired_jobs:
        return 0

    for job in expired_jobs:
        if job.result_object_key:
            await storage.delete_object(job.result_object_key)
        job.result_object_key = None
        record_audit_event(
            session,
            event_type="tryon_artifact_ttl_purged",
            user_id=job.user_id,
            metadata={"ttl_days": days},
        )

    await session.commit()
    return len(expired_jobs)


async def retention_scheduler_loop(stop_event: asyncio.Event) -> None:
    """Periodic background retention sweep when enabled via settings."""
    interval = max(60, settings.retention_sweep_interval_seconds)
    storage = get_object_storage()
    cache = get_photo_cache()
    while not stop_event.is_set():
        try:
            async with AsyncSessionLocal() as session:
                await purge_inactive_user_photos(
                    session,
                    storage=storage,
                    cache=cache,
                )
                await purge_expired_tryon_artifacts(
                    session,
                    storage=storage,
                )
        except Exception:
            # Never log PII; transient DB/storage errors retry on next sweep
            pass
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval)
        except TimeoutError:
            continue
