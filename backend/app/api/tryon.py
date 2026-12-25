"""F6-6, F6-7, F7-1, F7-2, F7-3, F7-6, F7-7: VTON REST, Quota, Deduplication, SSE, and Report."""

import json
import re
import uuid
from collections.abc import AsyncIterator
from contextlib import suppress
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai_engine.tryon.base import TryOnProvider, get_tryon_provider
from app.api.deps import get_client_ip, get_current_user
from app.core.circuit_breaker import CircuitBreakerOpenError, get_circuit_breaker
from app.core.config import settings
from app.core.errors import AppError
from app.core.request_id import get_request_id
from app.core.security import hmac_digest
from app.db.session import get_db_session
from app.models.auth import Consent, User
from app.models.body import BodyPhoto
from app.models.product import Product
from app.models.tryon import TryOnJob, TryOnProductQualityFlag, TryOnReport
from app.schemas.tryon import (
    TRYON_DISCLAIMER_TR,
    TryOnCreateRequest,
    TryOnJobResponse,
    TryOnReportRequest,
    TryOnReportResponse,
)
from app.services.audit import record_audit_event
from app.services.cost_telemetry import get_cost_telemetry_service
from app.services.storage import (
    ObjectStorage,
    assert_user_owns_object_key,
    get_object_storage,
)
from app.services.tryon.events import (
    TryOnEventBus,
    TryOnProgressEvent,
    format_sse_frame,
    get_tryon_event_bus,
)
from app.services.tryon.garment_preprocessor import map_to_vton_garment_category
from app.services.tryon.state_machine import (
    is_terminal_state,
    transition_tryon_job_state,
)
from app.services.tryon.worker import TryOnJobDispatcher, get_tryon_dispatcher
from app.services.tryon_quota import (
    TryOnQuotaService,
    get_tryon_quota_service,
    record_cost_ledger_entry,
    settle_job_quota_refund,
)

router = APIRouter(prefix="/api/v1/try-on", tags=["tryon"])

REQUIRED_VTON_CONSENTS: tuple[str, ...] = ("acik_riza_foto", "yurtdisi_aktarim_ai")

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_DIGITS_RE = re.compile(r"\+?\d[\d\s().-]{6,}\d")
_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)


def _sanitize_report_description(raw: str | None) -> str | None:
    """Strip emails, phone numbers, and URLs so zero PII is ever persisted in reports."""
    if raw is None:
        return None
    cleaned = raw.strip()
    if not cleaned:
        return None
    cleaned = _EMAIL_RE.sub("[redacted]", cleaned)
    cleaned = _URL_RE.sub("[redacted]", cleaned)
    cleaned = _PHONE_DIGITS_RE.sub("[redacted]", cleaned)
    return cleaned[:300]


async def _assert_vton_consents_active(session: AsyncSession, user_id: uuid.UUID) -> None:
    stmt = select(Consent.type).where(
        Consent.user_id == user_id,
        Consent.type.in_(REQUIRED_VTON_CONSENTS),
        Consent.revoked_at.is_(None),
    )
    active_types = set((await session.execute(stmt)).scalars().all())
    missing = [c for c in REQUIRED_VTON_CONSENTS if c not in active_types]
    if missing:
        raise AppError(
            code="CONSENT_REQUIRED",
            message=(
                "Sanal giydirme işlemi için fotoğraf işleme ve yurt dışı yapay zekâ "
                "aktarım açık rızalarının aktif olması gereklidir."
            ),
            status_code=403,
            missing_fields=missing,
        )


async def _get_owned_tryon_job(
    session: AsyncSession,
    *,
    job_id: uuid.UUID,
    user_id: uuid.UUID,
) -> TryOnJob:
    job = (
        await session.execute(select(TryOnJob).where(TryOnJob.id == job_id))
    ).scalar_one_or_none()
    if job is None:
        raise AppError(
            code="TRYON_JOB_NOT_FOUND",
            message="Sanal giydirme işi bulunamadı.",
            status_code=404,
        )
    if job.user_id != user_id:
        raise AppError(
            code="FORBIDDEN",
            message="Bu sanal giydirme işine erişim yetkiniz bulunmuyor.",
            status_code=403,
        )
    return job


async def _job_to_response(
    job: TryOnJob,
    *,
    storage: ObjectStorage,
    requesting_user_id: uuid.UUID,
    cached: bool = False,
) -> TryOnJobResponse:
    presigned_url: str | None = None
    expires_in: int | None = None
    if job.status == "done" and job.result_object_key:
        if await storage.object_exists(job.result_object_key):
            presigned_url, expires_in = await storage.create_presigned_download_url(
                requesting_user_id=requesting_user_id,
                object_key=job.result_object_key,
            )

    return TryOnJobResponse(
        job_id=str(job.id),
        product_id=str(job.product_id) if job.product_id is not None else None,
        body_photo_id=str(job.body_photo_id),
        product_hash=job.product_hash,
        garment_category=job.garment_category,  # type: ignore[arg-type]
        status=job.status,  # type: ignore[arg-type]
        stage=job.stage,  # type: ignore[arg-type]
        provider_name=job.provider_name,
        cached=cached,
        disclaimer_tr=TRYON_DISCLAIMER_TR,
        result_object_key=job.result_object_key,
        result_presigned_url=presigned_url,
        expires_in_seconds=expires_in,
        error_code=job.error_code,
        cost_units=job.cost_units,
        duration_ms=job.duration_ms,
        created_at=job.created_at,
        updated_at=job.updated_at,
        completed_at=job.completed_at,
    )


async def _find_recent_cached_tryon_job(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    body_photo_hash: str,
    product_hash: str,
    garment_category: str,
    storage: ObjectStorage,
    now: datetime,
) -> TryOnJob | None:
    """F7-2: Locate valid 30-day cached output for `(body_photo_hash, product_hash, category)`."""
    if not body_photo_hash:
        return None
    cutoff = now - timedelta(days=settings.tryon_dedup_window_days)
    stmt = (
        select(TryOnJob)
        .where(
            TryOnJob.user_id == user_id,
            TryOnJob.body_photo_hash == body_photo_hash,
            TryOnJob.product_hash == product_hash,
            TryOnJob.garment_category == garment_category,
            TryOnJob.status == "done",
            TryOnJob.result_object_key.is_not(None),
            TryOnJob.created_at >= cutoff,
        )
        .order_by(TryOnJob.created_at.desc())
        .limit(5)
    )
    candidates = list((await session.execute(stmt)).scalars().all())
    for candidate in candidates:
        if candidate.result_object_key and await storage.object_exists(candidate.result_object_key):
            return candidate
    return None


@router.post(
    "",
    response_model=TryOnJobResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def create_tryon_job(
    payload: TryOnCreateRequest,
    request: Request,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    storage: Annotated[ObjectStorage, Depends(get_object_storage)],
    provider: Annotated[TryOnProvider, Depends(get_tryon_provider)],
    dispatcher: Annotated[TryOnJobDispatcher, Depends(get_tryon_dispatcher)],
    event_bus: Annotated[TryOnEventBus, Depends(get_tryon_event_bus)],
    quota_service: Annotated[TryOnQuotaService, Depends(get_tryon_quota_service)],
    idempotency_key: Annotated[
        str | None,
        Header(alias="Idempotency-Key"),
    ] = None,
) -> TryOnJobResponse:
    cleaned_key = (idempotency_key or "").strip()
    if not cleaned_key:
        raise AppError(
            code="MISSING_IDEMPOTENCY_KEY",
            message="Idempotency-Key başlığı zorunludur.",
            status_code=400,
        )
    if len(cleaned_key) < 8 or len(cleaned_key) > 128:
        raise AppError(
            code="INVALID_IDEMPOTENCY_KEY",
            message="Idempotency-Key 8 ile 128 karakter arasında olmalıdır.",
            status_code=422,
        )

    # 1. Consent gate BEFORE touching quota or queue
    await _assert_vton_consents_active(session, current_user.id)

    # 2. Idempotency check (no quota deduction on duplicate Idempotency-Key)
    existing = (
        await session.execute(
            select(TryOnJob).where(
                TryOnJob.user_id == current_user.id,
                TryOnJob.idempotency_key == cleaned_key,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        if existing.product_id != payload.product_id:
            raise AppError(
                code="IDEMPOTENCY_KEY_CONFLICT",
                message="Bu Idempotency-Key farklı bir ürün isteği için zaten kullanılmış.",
                status_code=409,
            )
        return await _job_to_response(
            existing,
            storage=storage,
            requesting_user_id=current_user.id,
            cached=False,
        )

    # 3. Resolve product and validate garment category synchronously BEFORE quota/queue
    product = (
        await session.execute(select(Product).where(Product.id == payload.product_id))
    ).scalar_one_or_none()
    if product is None:
        raise AppError(
            code="PRODUCT_NOT_FOUND",
            message="Ürün kaydı bulunamadı.",
            status_code=404,
        )

    garment_category = map_to_vton_garment_category(product.category, product.title)

    if payload.garment_object_key:
        assert_user_owns_object_key(current_user.id, payload.garment_object_key)
        if not await storage.object_exists(payload.garment_object_key):
            raise AppError(
                code="GARMENT_OBJECT_NOT_FOUND",
                message="Belirtilen kıyafet görsel nesnesi bulunamadı.",
                status_code=404,
            )
    elif not product.image_url:
        raise AppError(
            code="GARMENT_IMAGE_MISSING",
            message="Sanal giydirme için ürün görseli bulunamadı.",
            status_code=422,
        )

    # 4. Resolve user's full-body photo
    if payload.body_photo_id is not None:
        body_photo = (
            await session.execute(
                select(BodyPhoto).where(BodyPhoto.id == payload.body_photo_id)
            )
        ).scalar_one_or_none()
        if body_photo is None:
            raise AppError(
                code="BODY_PHOTO_NOT_FOUND",
                message="Tam boy fotoğraf kaydı bulunamadı.",
                status_code=404,
            )
        if body_photo.user_id != current_user.id:
            raise AppError(
                code="FORBIDDEN",
                message="Bu fotoğrafa erişim yetkiniz bulunmuyor.",
                status_code=403,
            )
    else:
        body_photo = (
            await session.execute(
                select(BodyPhoto).where(BodyPhoto.user_id == current_user.id)
            )
        ).scalar_one_or_none()
        if body_photo is None:
            raise AppError(
                code="BODY_PHOTO_REQUIRED",
                message="Sanal giydirme için önce tam boy fotoğraf yüklemelisiniz.",
                status_code=422,
            )

    now = datetime.now(UTC)

    # 5. F7-2: 30-day deduplication cache on (body_photo_hash, product_hash, garment_category)
    cached_job = await _find_recent_cached_tryon_job(
        session,
        user_id=current_user.id,
        body_photo_hash=body_photo.sha256,
        product_hash=product.product_hash,
        garment_category=garment_category,
        storage=storage,
        now=now,
    )
    if cached_job is not None:
        record_cost_ledger_entry(
            session,
            user_id=current_user.id,
            job_id=cached_job.id,
            entry_type="cache_hit",
            delta_units=0,
            provider_cost_units=0,
            provider_name=cached_job.provider_name,
            reason_code="DEDUP_CACHE_HIT",
        )
        await session.commit()
        await get_cost_telemetry_service().record_usage(
            provider=cached_job.provider_name,
            operation="vton_dedup_cache",
            cache_hit=True,
            vton_credits=0,
            explicit_cost_usd=0.0,
        )
        return await _job_to_response(
            cached_job,
            storage=storage,
            requesting_user_id=current_user.id,
            cached=True,
        )

    # 5b. F11-4 & F11-8: Circuit breaker & budget kill-switch BEFORE quota reservation
    try:
        await get_circuit_breaker("vton").before_call()
    except CircuitBreakerOpenError as exc:
        raise AppError(
            code="AI_PROVIDER_TEMPORARILY_UNAVAILABLE",
            message=(
                "Sanal giydirme servisi geçici olarak kullanılamıyor. "
                "Kotanızdan düşüm yapılmadı, lütfen biraz sonra tekrar deneyin."
            ),
            status_code=503,
        ) from exc

    kill_active, _ = await get_cost_telemetry_service().is_vton_kill_switch_active(now)
    if kill_active:
        raise AppError(
            code="AI_BUDGET_LIMIT_REACHED",
            message=(
                "Günlük yapay zekâ maliyet limiti aşıldığı için yeni sanal giydirme "
                "işlemleri geçici olarak duraklatıldı. Kotanızdan düşüm yapılmadı."
            ),
            status_code=503,
        )

    # 6. F7-1: Atomic quota + single-active-job lock reservation BEFORE enqueueing
    new_job_id = uuid.uuid4()
    await quota_service.reserve(
        current_user.id,
        reservation_id=str(new_job_id),
        now=now,
    )

    try:
        job = TryOnJob(
            id=new_job_id,
            user_id=current_user.id,
            body_photo_id=body_photo.id,
            body_photo_hash=body_photo.sha256,
            product_id=product.id,
            product_hash=product.product_hash,
            garment_category=garment_category,
            idempotency_key=cleaned_key,
            status="queued",
            stage="queued",
            provider_name=provider.provider_name,
            cost_units=0,
            quota_settled=False,
            created_at=now,
            updated_at=now,
        )
        session.add(job)
        record_cost_ledger_entry(
            session,
            user_id=current_user.id,
            job_id=new_job_id,
            entry_type="reserve",
            delta_units=1,
            provider_cost_units=0,
            provider_name=provider.provider_name,
            reason_code="JOB_RESERVED",
        )
        record_audit_event(
            session,
            event_type="tryon_job_created",
            user_id=current_user.id,
            client_ip=get_client_ip(request),
            request_id=get_request_id(request),
            metadata={
                "garment_category": garment_category,
                "provider": provider.provider_name,
            },
        )
        await session.commit()
        await session.refresh(job)
    except IntegrityError:
        await session.rollback()
        await quota_service.refund(
            current_user.id,
            reservation_id=str(new_job_id),
            now=now,
        )
        concurrent_existing = (
            await session.execute(
                select(TryOnJob).where(
                    TryOnJob.user_id == current_user.id,
                    TryOnJob.idempotency_key == cleaned_key,
                )
            )
        ).scalar_one_or_none()
        if concurrent_existing is not None:
            return await _job_to_response(
                concurrent_existing,
                storage=storage,
                requesting_user_id=current_user.id,
            )
        raise AppError(
            code="CONFLICT",
            message="Sanal giydirme isteği mevcut kayıtla çakıştı.",
            status_code=409,
        ) from None
    except Exception:
        await session.rollback()
        await quota_service.refund(
            current_user.id,
            reservation_id=str(new_job_id),
            now=now,
        )
        raise

    await event_bus.publish(
        TryOnProgressEvent(
            event_type="stage_changed",
            job_id=str(job.id),
            status="queued",
            stage="queued",
        )
    )
    await dispatcher.enqueue(
        job.id,
        garment_object_key=payload.garment_object_key,
    )

    return await _job_to_response(
        job,
        storage=storage,
        requesting_user_id=current_user.id,
    )


@router.get("/{job_id}", response_model=TryOnJobResponse)
async def get_tryon_job(
    job_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    storage: Annotated[ObjectStorage, Depends(get_object_storage)],
) -> TryOnJobResponse:
    job = await _get_owned_tryon_job(session, job_id=job_id, user_id=current_user.id)
    return await _job_to_response(
        job,
        storage=storage,
        requesting_user_id=current_user.id,
    )


@router.post("/{job_id}/cancel", response_model=TryOnJobResponse)
async def cancel_tryon_job(
    job_id: uuid.UUID,
    request: Request,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    storage: Annotated[ObjectStorage, Depends(get_object_storage)],
    provider: Annotated[TryOnProvider, Depends(get_tryon_provider)],
    dispatcher: Annotated[TryOnJobDispatcher, Depends(get_tryon_dispatcher)],
    event_bus: Annotated[TryOnEventBus, Depends(get_tryon_event_bus)],
    quota_service: Annotated[TryOnQuotaService, Depends(get_tryon_quota_service)],
) -> TryOnJobResponse:
    job = await _get_owned_tryon_job(session, job_id=job_id, user_id=current_user.id)
    if job.status == "cancelled":
        return await _job_to_response(
            job,
            storage=storage,
            requesting_user_id=current_user.id,
        )

    prev_status = job.status
    provider_jid = job.provider_job_id
    job_created_at = job.created_at
    job_provider_name = job.provider_name

    updated = await transition_tryon_job_state(
        session,
        job_id=job.id,
        target_status="cancelled",
        error_code="TRYON_CANCELLED",
    )

    await dispatcher.cancel(job.id)
    if provider_jid:
        with suppress(Exception):
            await provider.cancel_tryon(provider_jid)

    # F7-3: Guaranteed atomic refund when cancelled in queue / prior to upstream GPU submission
    if prev_status == "queued" or provider_jid is None:
        refund_reason = (
            "CANCELLED_IN_QUEUE" if prev_status == "queued" else "CANCELLED_BEFORE_PROVIDER"
        )
        await settle_job_quota_refund(
            session,
            quota_service=quota_service,
            job_id=job.id,
            user_id=current_user.id,
            provider_name=job_provider_name,
            reason_code=refund_reason,
            job_created_at=job_created_at,
        )
    else:
        await session.execute(
            update(TryOnJob)
            .where(TryOnJob.id == job.id, TryOnJob.quota_settled.is_(False))
            .values(quota_settled=True)
        )
        await quota_service.release_active_only(current_user.id, reservation_id=str(job.id))

    await event_bus.publish(
        TryOnProgressEvent(
            event_type="failed",
            job_id=str(job.id),
            status="cancelled",
            stage="cancelled",
            error_code="TRYON_CANCELLED",
        )
    )

    record_audit_event(
        session,
        event_type="tryon_job_cancelled",
        user_id=current_user.id,
        client_ip=get_client_ip(request),
        request_id=get_request_id(request),
    )
    await session.commit()

    return await _job_to_response(
        updated,
        storage=storage,
        requesting_user_id=current_user.id,
    )


@router.get("/{job_id}/events")
async def stream_tryon_job_events(
    job_id: uuid.UUID,
    request: Request,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    storage: Annotated[ObjectStorage, Depends(get_object_storage)],
    event_bus: Annotated[TryOnEventBus, Depends(get_tryon_event_bus)],
) -> StreamingResponse:
    job = await _get_owned_tryon_job(session, job_id=job_id, user_id=current_user.id)
    initial_snapshot = await _job_to_response(
        job,
        storage=storage,
        requesting_user_id=current_user.id,
    )
    heartbeat_seconds = max(0.05, settings.tryon_sse_heartbeat_seconds)

    async def _event_generator() -> AsyncIterator[str]:
        emitted_signatures: set[tuple[str, str, str]] = set()

        async with event_bus.subscribe(job_id) as sub:
            first_pass = True
            while True:
                if await request.is_disconnected():
                    break

                wait_timeout = 0.02 if first_pass else heartbeat_seconds
                first_pass = False
                ev = await sub.get_next(timeout_seconds=wait_timeout)

                if ev is None:
                    if not emitted_signatures and is_terminal_state(initial_snapshot.status):
                        if initial_snapshot.status == "done":
                            synth = TryOnProgressEvent(
                                event_type="completed",
                                job_id=str(job_id),
                                status="done",
                                stage="done",
                                result_presigned_url=initial_snapshot.result_presigned_url,
                                expires_in_seconds=initial_snapshot.expires_in_seconds,
                            )
                        else:
                            synth = TryOnProgressEvent(
                                event_type="failed",
                                job_id=str(job_id),
                                status=initial_snapshot.status,
                                stage=initial_snapshot.stage,
                                error_code=initial_snapshot.error_code,
                            )
                        yield format_sse_frame(synth.event_type, synth.to_json())
                        break

                    yield format_sse_frame(
                        "ping",
                        json.dumps({"type": "ping", "job_id": str(job_id)}),
                    )
                    continue

                sig = (ev.event_type, ev.status, ev.stage)
                if sig in emitted_signatures:
                    continue
                emitted_signatures.add(sig)
                yield format_sse_frame(ev.event_type, ev.to_json())

                if ev.event_type in ("completed", "failed"):
                    break

    return StreamingResponse(
        _event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post(
    "/{job_id}/report",
    response_model=TryOnReportResponse,
    status_code=status.HTTP_201_CREATED,
)
async def report_tryon_job_output(
    job_id: uuid.UUID,
    payload: TryOnReportRequest,
    request: Request,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> TryOnReportResponse:
    """F7-7: Zero-PII generative AI output feedback endpoint (Google Play AI policy)."""
    job = await _get_owned_tryon_job(session, job_id=job_id, user_id=current_user.id)
    reporter_hash = hmac_digest("tryon_reporter", str(current_user.id))

    duplicate = (
        await session.execute(
            select(TryOnReport.id).where(
                TryOnReport.job_id == job.id,
                TryOnReport.reporter_hash == reporter_hash,
            )
        )
    ).scalar_one_or_none()
    if duplicate is not None:
        raise AppError(
            code="REPORT_ALREADY_SUBMITTED",
            message="Bu sanal giydirme sonucu için zaten bir bildirim gönderdiniz.",
            status_code=409,
        )

    now = datetime.now(UTC)
    sanitized_desc = _sanitize_report_description(payload.description)
    report_row = TryOnReport(
        job_id=job.id,
        reporter_hash=reporter_hash,
        product_id=job.product_id,
        product_hash=job.product_hash,
        reason=payload.reason,
        description_sanitized=sanitized_desc,
        created_at=now,
    )
    session.add(report_row)
    await session.flush()

    total_reports = int(
        (
            await session.execute(
                select(func.count(TryOnReport.id)).where(
                    TryOnReport.product_hash == job.product_hash
                )
            )
        ).scalar_one()
    )
    should_flag = total_reports >= settings.tryon_quality_flag_threshold

    quality_flag = (
        await session.execute(
            select(TryOnProductQualityFlag).where(
                TryOnProductQualityFlag.product_hash == job.product_hash
            )
        )
    ).scalar_one_or_none()

    newly_flagged = False
    if quality_flag is None:
        quality_flag = TryOnProductQualityFlag(
            product_hash=job.product_hash,
            product_id=job.product_id,
            report_count=total_reports,
            flagged_for_review=should_flag,
            last_reason=payload.reason,
            flagged_at=now if should_flag else None,
            updated_at=now,
        )
        session.add(quality_flag)
        newly_flagged = should_flag
    else:
        was_flagged = quality_flag.flagged_for_review
        quality_flag.report_count = total_reports
        quality_flag.last_reason = payload.reason
        quality_flag.updated_at = now
        if should_flag and not was_flagged:
            quality_flag.flagged_for_review = True
            quality_flag.flagged_at = now
            newly_flagged = True

    client_ip = get_client_ip(request)
    req_id = get_request_id(request)
    record_audit_event(
        session,
        event_type="tryon_output_reported",
        user_id=current_user.id,
        client_ip=client_ip,
        request_id=req_id,
        metadata={
            "reason": payload.reason,
            "product_report_count": total_reports,
            "flagged_for_review": quality_flag.flagged_for_review,
        },
    )
    if newly_flagged:
        record_audit_event(
            session,
            event_type="tryon_product_flagged_for_review",
            user_id=current_user.id,
            client_ip=client_ip,
            request_id=req_id,
            metadata={
                "product_hash": job.product_hash,
                "report_count": total_reports,
            },
        )

    await session.commit()
    await session.refresh(report_row)

    return TryOnReportResponse(
        report_id=str(report_row.id),
        job_id=str(job.id),
        reason=payload.reason,
        product_flagged_for_review=quality_flag.flagged_for_review,
        created_at=report_row.created_at,
    )
