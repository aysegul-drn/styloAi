"""F6-5: Dedicated `vton` async worker pipeline with 90s hard timeout, 1 retry, and Pub/Sub."""

import asyncio
import io
import time
import uuid
from contextlib import suppress
from dataclasses import dataclass
from typing import Protocol

from PIL import Image, ImageOps, UnidentifiedImageError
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
from app.core.config import settings
from app.core.errors import AppError
from app.db.session import AsyncSessionLocal
from app.models.body import BodyPhoto
from app.models.product import Product
from app.models.tryon import TryOnJob
from app.schemas.tryon import GarmentCategory, TryOnJobState
from app.services.photo_pipeline import detect_magic_image_format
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
from app.services.tryon.state_machine import (
    InvalidTryOnTransitionError,
    is_terminal_state,
    transition_tryon_job_state,
)

VTON_QUEUE_NAME = "vton"


@dataclass(frozen=True)
class TryOnWorkerConfig:
    queue_name: str = VTON_QUEUE_NAME
    hard_timeout_seconds: float = 90.0
    max_retries: int = 1
    retry_backoff_base_seconds: float = 1.0
    poll_interval_seconds: float = 0.05


def _sanitize_provider_output_to_webp(raw_output: bytes) -> bytes:
    """Verify magic bytes and re-encode provider output into clean EXIF-free WebP."""
    if not raw_output or detect_magic_image_format(raw_output) is None:
        raise AppError(
            code="INVALID_PROVIDER_OUTPUT",
            message="Sanal giydirme sağlayıcısı geçersiz görsel döndürdü.",
            status_code=502,
        )
    try:
        with Image.open(io.BytesIO(raw_output)) as img:
            transposed = ImageOps.exif_transpose(img)
            rgb = transposed.convert("RGB")
            clean = Image.new("RGB", rgb.size)
            clean.paste(rgb)
            if max(clean.size) > settings.body_photo_max_dimension:
                clean.thumbnail(
                    (settings.body_photo_max_dimension, settings.body_photo_max_dimension),
                    Image.Resampling.LANCZOS,
                )
            buf = io.BytesIO()
            clean.save(buf, format="WEBP", quality=88, method=4)
            return buf.getvalue()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise AppError(
            code="INVALID_PROVIDER_OUTPUT",
            message="Sanal giydirme sonucu işlenemedi.",
            status_code=502,
        ) from exc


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
    worker_config: TryOnWorkerConfig | None = None,
) -> None:
    """Execute full VTON pipeline on dedicated worker context with 90s hard timeout."""
    obj_storage = storage or get_object_storage()
    vton_provider = provider or get_tryon_provider()
    garment_fetcher = image_fetcher or get_safe_garment_image_fetcher()
    bus = event_bus or get_tryon_event_bus()
    cfg = worker_config or TryOnWorkerConfig(
        queue_name=settings.tryon_queue_name,
        hard_timeout_seconds=settings.tryon_job_hard_timeout_seconds,
        max_retries=settings.tryon_retry_max_attempts,
        retry_backoff_base_seconds=settings.tryon_retry_backoff_seconds,
    )

    started_at = time.monotonic()
    tracked_provider_job_id: list[str] = []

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
            if job is None or is_terminal_state(job.status):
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

        # Stage 4: postprocessing
        if await _advance("postprocessing", provider_job_id=provider_jid) is None:
            if provider_jid:
                with suppress(Exception):
                    await vton_provider.cancel_tryon(provider_jid)
            return

        clean_result_webp = await asyncio.to_thread(
            _sanitize_provider_output_to_webp,
            provider_result.result_image_bytes,
        )
        result_key = generate_vton_result_object_key(user_id, job_id)
        await obj_storage.put_private_object(
            object_key=result_key,
            data=clean_result_webp,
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
            # Job was cancelled concurrently right before completion; clean up orphan output.
            await obj_storage.delete_object(result_key)

    try:
        await asyncio.wait_for(_pipeline(), timeout=cfg.hard_timeout_seconds)
    except TimeoutError:
        if tracked_provider_job_id:
            with suppress(Exception):
                await vton_provider.cancel_tryon(tracked_provider_job_id[0])
        elapsed_ms = int((time.monotonic() - started_at) * 1000)
        await _advance(
            "failed",
            provider_job_id=tracked_provider_job_id[0] if tracked_provider_job_id else None,
            error_code="TRYON_TIMEOUT",
            duration_ms=elapsed_ms,
        )
    except asyncio.CancelledError:
        if tracked_provider_job_id:
            with suppress(Exception):
                await vton_provider.cancel_tryon(tracked_provider_job_id[0])
        raise
    except (AppError, TryOnProviderTransientError, TryOnProviderPermanentError) as exc:
        elapsed_ms = int((time.monotonic() - started_at) * 1000)
        err_code = getattr(exc, "code", "TRYON_FAILED")
        await _advance(
            "failed",
            provider_job_id=tracked_provider_job_id[0] if tracked_provider_job_id else None,
            error_code=str(err_code),
            duration_ms=elapsed_ms,
        )
    except Exception:
        elapsed_ms = int((time.monotonic() - started_at) * 1000)
        await _advance(
            "failed",
            provider_job_id=tracked_provider_job_id[0] if tracked_provider_job_id else None,
            error_code="TRYON_INTERNAL_ERROR",
            duration_ms=elapsed_ms,
        )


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
        worker_config: TryOnWorkerConfig | None = None,
    ) -> None:
        self.queue_name = (
            worker_config.queue_name if worker_config else settings.tryon_queue_name
        )
        self._session_maker = session_maker
        self._storage = storage
        self._provider = provider
        self._image_fetcher = image_fetcher
        self._event_bus = event_bus
        self._worker_config = worker_config
        self._tasks: dict[uuid.UUID, asyncio.Task[None]] = {}

    async def enqueue(
        self,
        job_id: uuid.UUID,
        *,
        garment_object_key: str | None = None,
    ) -> None:
        task = asyncio.create_task(
            execute_tryon_job(
                job_id,
                garment_object_key=garment_object_key,
                session_maker=self._session_maker,
                storage=self._storage,
                provider=self._provider,
                image_fetcher=self._image_fetcher,
                event_bus=self._event_bus,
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
