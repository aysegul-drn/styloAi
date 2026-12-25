"""F6-5 & F7-3/F7-4/F7-6: Dedicated `vton` async worker with quota settlement & AI watermark."""

import asyncio
import time
import uuid
from contextlib import suppress
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.ai_engine.tryon.base import (
    TryOnProvider,
    TryOnProviderPermanentError,
    TryOnProviderResult,
    TryOnProviderTransientError,
    TryOnSubmission,
    get_tryon_provider,
)
from app.core.circuit_breaker import get_circuit_breaker
from app.core.config import settings
from app.core.errors import AppError
from app.db.session import AsyncSessionLocal
from app.models.body import BodyPhoto
from app.models.product import Product
from app.models.tryon import TryOnJob
from app.schemas.tryon import GarmentCategory, TryOnJobState
from app.services.cost_telemetry import get_cost_telemetry_service
from app.services.storage import (
    ObjectStorage,
    generate_vton_result_object_key,
    get_object_storage,
)
from app.services.tryon.events import (
    TryOnEventBus,
    TryOnProgressEvent,
    get_tryon_event_bus,
)
from app.services.tryon.garment_preprocessor import (
    SafeGarmentImageFetcher,
    get_safe_garment_image_fetcher,
    load_and_preprocess_garment,
)
from app.services.tryon.postprocessor import postprocess_and_watermark_tryon_output
from app.services.tryon.reaper import record_dead_letter_job
from app.services.tryon.state_machine import (
    InvalidTryOnTransitionError,
    is_terminal_state,
    transition_tryon_job_state,
)
from app.services.tryon_quota import (
    TryOnQuotaService,
    get_tryon_quota_service,
    settle_job_quota_commit,
    settle_job_quota_refund,
)

VTON_QUEUE_NAME = "vton"


@dataclass(frozen=True)
class TryOnWorkerConfig:
    queue_name: str = VTON_QUEUE_NAME
    hard_timeout_seconds: float = 90.0
    max_retries: int = 1
    retry_backoff_base_seconds: float = 1.0
    poll_interval_seconds: float = 0.05


async def _run_provider_with_single_retry(
    *,
    submission: TryOnSubmission,
    provider: TryOnProvider,
    config: TryOnWorkerConfig,
    on_provider_job_id: list[str],
) -> TryOnProviderResult:
    """Submit and poll VTON provider with 1 exponential-backoff retry on transient 5xx/timeout."""
    max_attempts = 1 + max(0, config.max_retries)
    last_transient: TryOnProviderTransientError | None = None

    for attempt in range(max_attempts):
        if attempt > 0:
            backoff = config.retry_backoff_base_seconds * (2 ** (attempt - 1))
            if backoff > 0:
                await asyncio.sleep(backoff)

        try:
            receipt = await provider.submit_tryon(submission)
            on_provider_job_id.clear()
            on_provider_job_id.append(receipt.provider_job_id)

            while True:
                result = await provider.fetch_result(receipt.provider_job_id)
                if result.status in ("pending", "processing"):
                    if config.poll_interval_seconds > 0:
                        await asyncio.sleep(config.poll_interval_seconds)
                    continue
                return result
        except TryOnProviderTransientError as exc:
            last_transient = exc
            if on_provider_job_id:
                with suppress(Exception):
                    await provider.cancel_tryon(on_provider_job_id[0])
            continue

    assert last_transient is not None
    raise last_transient


async def execute_tryon_job(
    job_id: uuid.UUID,
    *,
    garment_object_key: str | None = None,
    session_maker: async_sessionmaker[AsyncSession] = AsyncSessionLocal,
    storage: ObjectStorage | None = None,
    provider: TryOnProvider | None = None,
    image_fetcher: SafeGarmentImageFetcher | None = None,
    event_bus: TryOnEventBus | None = None,
    quota_service: TryOnQuotaService | None = None,
    worker_config: TryOnWorkerConfig | None = None,
) -> None:
    """Execute full VTON pipeline on dedicated worker context with 90s hard timeout."""
    obj_storage = storage or get_object_storage()
    vton_provider = provider or get_tryon_provider()
    garment_fetcher = image_fetcher or get_safe_garment_image_fetcher()
    bus = event_bus or get_tryon_event_bus()
    q_svc = quota_service or get_tryon_quota_service()
    cfg = worker_config or TryOnWorkerConfig(
        queue_name=settings.tryon_queue_name,
        hard_timeout_seconds=settings.tryon_job_hard_timeout_seconds,
        max_retries=settings.tryon_retry_max_attempts,
        retry_backoff_base_seconds=settings.tryon_retry_backoff_seconds,
    )

    started_at = time.monotonic()
    tracked_provider_job_id: list[str] = []
    job_meta_user_id: list[uuid.UUID] = []
    job_meta_provider_name: list[str] = [vton_provider.provider_name]
    job_meta_created_at: list[datetime] = []

    async def _settle_refund(reason: str) -> None:
        async with session_maker() as session:
            if not job_meta_user_id:
                job = (
                    await session.execute(select(TryOnJob).where(TryOnJob.id == job_id))
                ).scalar_one_or_none()
                if job is None:
                    return
                job_meta_user_id.append(job.user_id)
                job_meta_provider_name[0] = job.provider_name
                job_meta_created_at.append(job.created_at)
            await settle_job_quota_refund(
                session,
                quota_service=q_svc,
                job_id=job_id,
                user_id=job_meta_user_id[0],
                provider_name=job_meta_provider_name[0],
                reason_code=reason,
                job_created_at=job_meta_created_at[0] if job_meta_created_at else None,
            )

    async def _settle_commit(cost_units: int) -> None:
        if not job_meta_user_id:
            return
        async with session_maker() as session:
            await settle_job_quota_commit(
                session,
                quota_service=q_svc,
                job_id=job_id,
                user_id=job_meta_user_id[0],
                provider_name=job_meta_provider_name[0],
                provider_cost_units=cost_units,
            )

    async def _advance(
        target: TryOnJobState,
        *,
        provider_job_id: str | None = None,
        result_object_key: str | None = None,
        error_code: str | None = None,
        cost_units: int | None = None,
        duration_ms: int | None = None,
    ) -> TryOnJob | None:
        async with session_maker() as session:
            try:
                updated = await transition_tryon_job_state(
                    session,
                    job_id=job_id,
                    target_status=target,
                    provider_job_id=provider_job_id,
                    result_object_key=result_object_key,
                    error_code=error_code,
                    cost_units=cost_units,
                    duration_ms=duration_ms,
                )
            except InvalidTryOnTransitionError:
                return None

        if target == "done" and updated.result_object_key:
            await _settle_commit(updated.cost_units)
            presigned_url, ttl = await obj_storage.create_presigned_download_url(
                requesting_user_id=updated.user_id,
                object_key=updated.result_object_key,
            )
            await bus.publish(
                TryOnProgressEvent(
                    event_type="completed",
                    job_id=str(job_id),
                    status="done",
                    stage="done",
                    result_presigned_url=presigned_url,
                    expires_in_seconds=ttl,
                )
            )
        elif target in ("failed", "cancelled"):
            await _settle_refund(updated.error_code or "TRYON_FAILED")
            await bus.publish(
                TryOnProgressEvent(
                    event_type="failed",
                    job_id=str(job_id),
                    status=target,
                    stage=target,
                    error_code=updated.error_code,
                )
            )
        else:
            await bus.publish(
                TryOnProgressEvent(
                    event_type="stage_changed",
                    job_id=str(job_id),
                    status=target,
                    stage=target,
                )
            )
        return updated

    async def _pipeline() -> None:
        async with session_maker() as session:
            job = (
                await session.execute(select(TryOnJob).where(TryOnJob.id == job_id))
            ).scalar_one_or_none()
            if job is None:
                return
            job_meta_user_id.append(job.user_id)
            job_meta_provider_name[0] = job.provider_name
            job_meta_created_at.append(job.created_at)
            if is_terminal_state(job.status):
                return

            body_photo = (
                await session.execute(
                    select(BodyPhoto).where(BodyPhoto.id == job.body_photo_id)
                )
            ).scalar_one_or_none()
            product = (
                (
                    await session.execute(
                        select(Product).where(Product.id == job.product_id)
                    )
                ).scalar_one_or_none()
                if job.product_id is not None
                else None
            )
            user_id = job.user_id
            garment_cat: GarmentCategory = job.garment_category  # type: ignore[assignment]
            body_photo_key = body_photo.object_key if body_photo is not None else None
            prod_category = product.category if product is not None else garment_cat
            prod_title = product.title if product is not None else None
            prod_image_url = product.image_url if product is not None else None

        # Stage 1: preprocessing
        if await _advance("preprocessing") is None:
            return

        if not body_photo_key:
            raise AppError(
                code="BODY_PHOTO_NOT_FOUND",
                message="Kullanıcı tam boy fotoğrafı bulunamadı.",
                status_code=422,
            )

        person_bytes = await obj_storage.get_private_object_bytes(
            requesting_user_id=user_id,
            object_key=body_photo_key,
        )
        preprocessed_garment = await load_and_preprocess_garment(
            user_id=user_id,
            raw_category=prod_category,
            product_title=prod_title,
            image_url=prod_image_url,
            garment_object_key=garment_object_key,
            storage=obj_storage,
            image_fetcher=garment_fetcher,
        )

        # Stage 2: parsing_garment
        if await _advance("parsing_garment") is None:
            return

        submission = TryOnSubmission(
            job_id=job_id,
            person_image_bytes=person_bytes,
            garment_image_bytes=preprocessed_garment.webp_bytes,
            garment_category=garment_cat,
        )

        # Stage 3: fitting
        if await _advance("fitting") is None:
            return

        provider_result = await _run_provider_with_single_retry(
            submission=submission,
            provider=vton_provider,
            config=cfg,
            on_provider_job_id=tracked_provider_job_id,
        )
        provider_jid = tracked_provider_job_id[0] if tracked_provider_job_id else None

        if provider_result.status == "cancelled":
            if provider_jid:
                with suppress(Exception):
                    await vton_provider.cancel_tryon(provider_jid)
            elapsed_ms = int((time.monotonic() - started_at) * 1000)
            await _advance(
                "cancelled",
                provider_job_id=provider_jid,
                error_code="TRYON_CANCELLED",
                duration_ms=elapsed_ms,
            )
            return

        if provider_result.status != "succeeded" or not provider_result.result_image_bytes:
            raise TryOnProviderPermanentError(
                provider_result.error_code or "PROVIDER_GENERATION_FAILED",
                "VTON provider failed to generate output image.",
            )

        # Stage 4: postprocessing (EXIF strip + safety filter + visible AI badge + C2PA/XMP)
        if await _advance("postprocessing", provider_job_id=provider_jid) is None:
            if provider_jid:
                with suppress(Exception):
                    await vton_provider.cancel_tryon(provider_jid)
            return

        watermarked_webp = await asyncio.to_thread(
            postprocess_and_watermark_tryon_output,
            provider_result.result_image_bytes,
        )
        result_key = generate_vton_result_object_key(user_id, job_id)
        await obj_storage.put_private_object(
            object_key=result_key,
            data=watermarked_webp,
            content_type="image/webp",
        )

        # Stage 5: done
        elapsed_ms = int((time.monotonic() - started_at) * 1000)
        done_job = await _advance(
            "done",
            provider_job_id=provider_jid,
            result_object_key=result_key,
            cost_units=provider_result.cost_units,
            duration_ms=elapsed_ms,
        )
        if done_job is None:
            await obj_storage.delete_object(result_key)
        else:
            await get_circuit_breaker("vton").record_success()
            await get_cost_telemetry_service().record_usage(
                provider=vton_provider.provider_name,
                operation="vton_generate",
                duration_ms=float(elapsed_ms),
                cache_hit=False,
                vton_credits=max(1, provider_result.cost_units),
            )

    try:
        await asyncio.wait_for(_pipeline(), timeout=cfg.hard_timeout_seconds)
    except TimeoutError:
        await get_circuit_breaker("vton").record_failure()
        if tracked_provider_job_id:
            with suppress(Exception):
                await vton_provider.cancel_tryon(tracked_provider_job_id[0])
        elapsed_ms = int((time.monotonic() - started_at) * 1000)
        if (
            await _advance(
                "failed",
                provider_job_id=tracked_provider_job_id[0] if tracked_provider_job_id else None,
                error_code="TRYON_TIMEOUT",
                duration_ms=elapsed_ms,
            )
            is None
        ):
            await _settle_refund("TRYON_TIMEOUT")
    except asyncio.CancelledError:
        if tracked_provider_job_id:
            with suppress(Exception):
                await vton_provider.cancel_tryon(tracked_provider_job_id[0])
        raise
    except (AppError, TryOnProviderTransientError, TryOnProviderPermanentError) as exc:
        if isinstance(exc, TryOnProviderTransientError):
            await get_circuit_breaker("vton").record_failure()
        elapsed_ms = int((time.monotonic() - started_at) * 1000)
        err_code = str(getattr(exc, "code", "TRYON_FAILED"))
        failed_job = await _advance(
            "failed",
            provider_job_id=tracked_provider_job_id[0] if tracked_provider_job_id else None,
            error_code=err_code,
            duration_ms=elapsed_ms,
        )
        if failed_job is None:
            await _settle_refund(err_code)
        elif isinstance(exc, TryOnProviderPermanentError):
            async with session_maker() as dlq_session:
                await record_dead_letter_job(
                    dlq_session,
                    job=failed_job,
                    error_code=err_code,
                    failure_reason=str(exc)[:300],
                )
                await dlq_session.commit()
    except Exception:
        await get_circuit_breaker("vton").record_failure()
        elapsed_ms = int((time.monotonic() - started_at) * 1000)
        if (
            await _advance(
                "failed",
                provider_job_id=tracked_provider_job_id[0] if tracked_provider_job_id else None,
                error_code="TRYON_INTERNAL_ERROR",
                duration_ms=elapsed_ms,
            )
            is None
        ):
            await _settle_refund("TRYON_INTERNAL_ERROR")


class TryOnJobDispatcher(Protocol):
    queue_name: str

    async def enqueue(
        self,
        job_id: uuid.UUID,
        *,
        garment_object_key: str | None = None,
    ) -> None: ...

    async def cancel(self, job_id: uuid.UUID) -> None: ...


class InProcessTryOnJobDispatcher:
    """Async background task dispatcher targeting the logical `vton` queue for local/test runs."""

    def __init__(
        self,
        *,
        session_maker: async_sessionmaker[AsyncSession] = AsyncSessionLocal,
        storage: ObjectStorage | None = None,
        provider: TryOnProvider | None = None,
        image_fetcher: SafeGarmentImageFetcher | None = None,
        event_bus: TryOnEventBus | None = None,
        quota_service: TryOnQuotaService | None = None,
        worker_config: TryOnWorkerConfig | None = None,
        auto_start: bool = True,
    ) -> None:
        self.queue_name = (
            worker_config.queue_name if worker_config else settings.tryon_queue_name
        )
        self._session_maker = session_maker
        self._storage = storage
        self._provider = provider
        self._image_fetcher = image_fetcher
        self._event_bus = event_bus
        self._quota_service = quota_service
        self._worker_config = worker_config
        self.auto_start = auto_start
        self._tasks: dict[uuid.UUID, asyncio.Task[None]] = {}

    async def enqueue(
        self,
        job_id: uuid.UUID,
        *,
        garment_object_key: str | None = None,
    ) -> None:
        if not self.auto_start:
            return
        task = asyncio.create_task(
            execute_tryon_job(
                job_id,
                garment_object_key=garment_object_key,
                session_maker=self._session_maker,
                storage=self._storage,
                provider=self._provider,
                image_fetcher=self._image_fetcher,
                event_bus=self._event_bus,
                quota_service=self._quota_service,
                worker_config=self._worker_config,
            )
        )
        self._tasks[job_id] = task
        task.add_done_callback(lambda _: self._tasks.pop(job_id, None))

    async def cancel(self, job_id: uuid.UUID) -> None:
        task = self._tasks.pop(job_id, None)
        if task is not None and not task.done():
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    async def wait_all(self) -> None:
        pending = [t for t in self._tasks.values() if not t.done()]
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)


class ArqTryOnJobDispatcher:
    """Production ARQ Redis dispatcher enqueueing jobs onto dedicated `vton` queue."""

    def __init__(self, redis_url: str, *, queue_name: str = VTON_QUEUE_NAME) -> None:
        self.queue_name = queue_name
        self._redis_url = redis_url

    async def enqueue(
        self,
        job_id: uuid.UUID,
        *,
        garment_object_key: str | None = None,
    ) -> None:
        from arq import create_pool
        from arq.connections import RedisSettings

        pool = await create_pool(RedisSettings.from_dsn(self._redis_url))
        try:
            await pool.enqueue_job(
                "run_vton_job",
                str(job_id),
                garment_object_key,
                _job_id=f"vton:{job_id}",
                _queue_name=self.queue_name,
            )
        finally:
            await pool.aclose()

    async def cancel(self, job_id: uuid.UUID) -> None:
        from arq import create_pool
        from arq.connections import RedisSettings
        from arq.jobs import Job

        pool = await create_pool(RedisSettings.from_dsn(self._redis_url))
        try:
            arq_job = Job(f"vton:{job_id}", redis=pool, _queue_name=self.queue_name)
            with suppress(Exception):
                await arq_job.abort(timeout=1.0)
        finally:
            await pool.aclose()


_inprocess_dispatcher = InProcessTryOnJobDispatcher()
_arq_dispatcher: ArqTryOnJobDispatcher | None = None


def get_tryon_dispatcher() -> TryOnJobDispatcher:
    global _arq_dispatcher
    if (
        settings.tryon_queue_backend == "arq"
        and not settings.redis_url.startswith("memory://")
        and settings.app_env != "test"
    ):
        if _arq_dispatcher is None:
            _arq_dispatcher = ArqTryOnJobDispatcher(
                settings.redis_url,
                queue_name=settings.tryon_queue_name,
            )
        return _arq_dispatcher
    return _inprocess_dispatcher
