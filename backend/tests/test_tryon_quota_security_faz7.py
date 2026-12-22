"""F7-8: Quota, concurrency, refund, deduplication, AI watermark, report, and IDOR tests."""

import asyncio
import hashlib
import io
import uuid
from collections.abc import AsyncGenerator
from datetime import UTC, datetime, timedelta

import numpy as np
import pytest
from httpx import ASGITransport, AsyncClient
from PIL import Image
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.ai_engine.tryon.base import (
    FakeTryOnProvider,
    TryOnProviderResult,
    TryOnSubmission,
    TryOnSubmitReceipt,
    get_tryon_provider,
)
from app.core.config import settings
from app.db.base import Base
from app.db.session import get_db_session
from app.main import create_app
from app.models.body import BodyPhoto
from app.models.product import Product
from app.models.tryon import CostLedgerEntry, TryOnProductQualityFlag, TryOnReport
from app.schemas.tryon import TRYON_DISCLAIMER_TR
from app.services.notifications import ConsoleSmsProvider, get_sms_provider
from app.services.rate_limit import InMemoryRateLimiter, get_rate_limiter
from app.services.retention import purge_expired_tryon_artifacts
from app.services.storage import (
    EncryptedMemoryObjectStorage,
    InMemoryPhotoArtifactCache,
    generate_body_photo_object_key,
    get_object_storage,
    get_photo_cache,
)
from app.services.tryon.events import InMemoryTryOnEventBus, get_tryon_event_bus
from app.services.tryon.worker import (
    InProcessTryOnJobDispatcher,
    TryOnWorkerConfig,
    get_tryon_dispatcher,
)
from app.services.tryon_quota import InMemoryTryOnQuotaService, get_tryon_quota_service


def _build_patterned_image_bytes(
    *,
    width: int = 640,
    height: int = 960,
    bg_rgb: tuple[int, int, int] = (244, 243, 239),
    fg_rgb: tuple[int, int, int] = (27, 67, 50),
    fmt: str = "WEBP",
) -> bytes:
    img = Image.new("RGB", (width, height), color=bg_rgb)
    fg = Image.new("RGB", (width // 2, (height * 3) // 5), color=fg_rgb)
    img.paste(fg, (width // 4, height // 5))
    buf = io.BytesIO()
    img.save(buf, format=fmt, quality=90)
    return buf.getvalue()


class ConfigurableGarmentImageFetcher:
    def __init__(self) -> None:
        self.override_bytes_by_url: dict[str, bytes] = {}
        self._default = _build_patterned_image_bytes(width=900, height=1100, fmt="JPEG")

    async def fetch_image_bytes(self, url: str) -> bytes:
        if url in self.override_bytes_by_url:
            return self.override_bytes_by_url[url]
        return self._default


class CustomOutputFakeProvider(FakeTryOnProvider):
    """Extends FakeTryOnProvider with optional custom output bytes to test safety rejections."""

    custom_output_bytes: bytes | None = None

    async def submit_tryon(self, submission: TryOnSubmission) -> TryOnSubmitReceipt:
        receipt = await super().submit_tryon(submission)
        if self.custom_output_bytes is not None and receipt.provider_job_id in self._jobs:
            self._jobs[receipt.provider_job_id].result_bytes = self.custom_output_bytes
        return receipt

    async def fetch_result(self, provider_job_id: str) -> TryOnProviderResult:
        return await super().fetch_result(provider_job_id)


class Faz7TestContext:
    def __init__(
        self,
        *,
        client: AsyncClient,
        session_maker: async_sessionmaker[AsyncSession],
        storage: EncryptedMemoryObjectStorage,
        provider: CustomOutputFakeProvider,
        quota: InMemoryTryOnQuotaService,
        dispatcher: InProcessTryOnJobDispatcher,
        fetcher: ConfigurableGarmentImageFetcher,
    ) -> None:
        self.client = client
        self.session_maker = session_maker
        self.storage = storage
        self.provider = provider
        self.quota = quota
        self.dispatcher = dispatcher
        self.fetcher = fetcher


@pytest.fixture
async def ctx() -> AsyncGenerator[Faz7TestContext, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    storage = EncryptedMemoryObjectStorage(bucket_name="styloai-faz7-private")
    photo_cache = InMemoryPhotoArtifactCache()
    provider = CustomOutputFakeProvider(poll_steps_before_ready=1, simulated_delay_seconds=0.01)
    event_bus = InMemoryTryOnEventBus()
    quota = InMemoryTryOnQuotaService()
    fetcher = ConfigurableGarmentImageFetcher()
    worker_cfg = TryOnWorkerConfig(
        queue_name="vton",
        hard_timeout_seconds=90.0,
        max_retries=1,
        retry_backoff_base_seconds=0.01,
        poll_interval_seconds=0.01,
    )
    dispatcher = InProcessTryOnJobDispatcher(
        session_maker=session_maker,
        storage=storage,
        provider=provider,
        image_fetcher=fetcher,
        event_bus=event_bus,
        quota_service=quota,
        worker_config=worker_cfg,
    )

    app = create_app()

    async def override_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_maker() as session:
            yield session

    app.dependency_overrides[get_db_session] = override_db
    app.dependency_overrides[get_object_storage] = lambda: storage
    app.dependency_overrides[get_photo_cache] = lambda: photo_cache
    app.dependency_overrides[get_tryon_provider] = lambda: provider
    app.dependency_overrides[get_tryon_event_bus] = lambda: event_bus
    app.dependency_overrides[get_tryon_quota_service] = lambda: quota
    app.dependency_overrides[get_tryon_dispatcher] = lambda: dispatcher
    app.dependency_overrides[get_rate_limiter] = lambda: InMemoryRateLimiter()
    app.dependency_overrides[get_sms_provider] = lambda: ConsoleSmsProvider()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield Faz7TestContext(
            client=client,
            session_maker=session_maker,
            storage=storage,
            provider=provider,
            quota=quota,
            dispatcher=dispatcher,
            fetcher=fetcher,
        )
        await dispatcher.wait_all()

    await engine.dispose()


async def _create_user_and_photo(
    ctx: Faz7TestContext,
    *,
    email: str,
) -> tuple[str, uuid.UUID, uuid.UUID]:
    reg = await ctx.client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Zeynep",
            "last_name": "Kaya",
            "email": email,
            "password": "StrongPassword123!",
            "birth_year": 1998,
            "is_adult_confirmed": True,
            "consents": [
                {"type": "kvkk_aydinlatma", "version": "v1.0", "granted": True},
                {"type": "acik_riza_foto", "version": "v1.0", "granted": True},
                {"type": "yurtdisi_aktarim_ai", "version": "v1.0", "granted": True},
            ],
        },
    )
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]

    me = await ctx.client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    user_id = uuid.UUID(me.json()["id"])

    person_bytes = _build_patterned_image_bytes(width=640, height=960, fmt="WEBP")
    photo_key = generate_body_photo_object_key(user_id)
    await ctx.storage.put_private_object(
        object_key=photo_key,
        data=person_bytes,
        content_type="image/webp",
    )
    async with ctx.session_maker() as session:
        bp = BodyPhoto(
            user_id=user_id,
            object_key=photo_key,
            width=640,
            height=960,
            size_bytes=len(person_bytes),
            content_type="image/webp",
            sha256=hashlib.sha256(person_bytes).hexdigest(),
        )
        session.add(bp)
        await session.commit()
        await session.refresh(bp)
        photo_id = bp.id

    return token, user_id, photo_id


async def _insert_product(
    ctx: Faz7TestContext,
    *,
    slug: str,
    category: str = "Gömlek",
    title: str = "Keten Poplin Gömlek",
    image_url: str | None = None,
) -> uuid.UUID:
    img_url = image_url or f"https://cdn.dsmcdn.com/ty100/{slug}.jpg"
    async with ctx.session_maker() as session:
        product = Product(
            product_hash=hashlib.sha256(f"prod:{slug}".encode()).hexdigest(),
            normalized_url=f"https://www.trendyol.com/marka/{slug}-p-999",
            title=title,
            brand="StyloStudio",
            category=category,
            image_url=img_url,
            source="link_jsonld",
            confidence=0.95,
        )
        session.add(product)
        await session.commit()
        await session.refresh(product)
        return product.id


async def test_five_concurrent_tryon_requests_accept_only_one(ctx: Faz7TestContext) -> None:
    """F7-1 & F7-8: 5 parallel POST /try-on requests accept strictly 1 and reject 4 with 409."""
    ctx.provider.simulated_delay_seconds = 0.08
    token, user_id, _ = await _create_user_and_photo(ctx, email="race5@example.com")
    product_ids = [
        await _insert_product(ctx, slug=f"race-shirt-{idx}")
        for idx in range(5)
    ]

    async def _fire(idx: int) -> tuple[int, dict[str, object]]:
        resp = await ctx.client.post(
            "/api/v1/try-on",
            headers={
                "Authorization": f"Bearer {token}",
                "Idempotency-Key": f"idem-parallel-race-{idx:04d}",
            },
            json={"product_id": str(product_ids[idx])},
        )
        return resp.status_code, resp.json()

    outcomes = await asyncio.gather(*(_fire(i) for i in range(5)))
    accepted = [body for code, body in outcomes if code == 202]
    rejected = [body for code, body in outcomes if code == 409]

    assert len(accepted) == 1
    assert len(rejected) == 4
    for err_body in rejected:
        err_obj = err_body["error"]  # type: ignore[index]
        assert err_obj["code"] == "TRYON_ALREADY_IN_PROGRESS"

    await ctx.dispatcher.wait_all()
    daily_used, monthly_used, active_lock = await ctx.quota.get_usage(user_id)
    assert daily_used == 1
    assert monthly_used == 1
    assert active_lock is None


async def test_daily_and_monthly_quota_limits_enforced(
    ctx: Faz7TestContext,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """F7-1: Enforce configurable daily (N) and monthly (M) VTON quotas."""
    monkeypatch.setattr(settings, "tryon_daily_limit", 2)
    monkeypatch.setattr(settings, "tryon_monthly_limit", 3)

    token, _, _ = await _create_user_and_photo(ctx, email="quota_limits@example.com")
    p1 = await _insert_product(ctx, slug="q-item-1")
    p2 = await _insert_product(ctx, slug="q-item-2")
    p3 = await _insert_product(ctx, slug="q-item-3")

    for idx, pid in enumerate((p1, p2), start=1):
        resp = await ctx.client.post(
            "/api/v1/try-on",
            headers={
                "Authorization": f"Bearer {token}",
                "Idempotency-Key": f"idem-quota-ok-{idx:03d}",
            },
            json={"product_id": str(pid)},
        )
        assert resp.status_code == 202
        await ctx.dispatcher.wait_all()

    daily_blocked = await ctx.client.post(
        "/api/v1/try-on",
        headers={
            "Authorization": f"Bearer {token}",
            "Idempotency-Key": "idem-quota-daily-exceeded",
        },
        json={"product_id": str(p3)},
    )
    assert daily_blocked.status_code == 429
    assert daily_blocked.json()["error"]["code"] == "TRYON_DAILY_QUOTA_EXCEEDED"

    # Raise daily limit above monthly limit to verify monthly ceiling
    monkeypatch.setattr(settings, "tryon_daily_limit", 10)
    monkeypatch.setattr(settings, "tryon_monthly_limit", 2)
    monthly_blocked = await ctx.client.post(
        "/api/v1/try-on",
        headers={
            "Authorization": f"Bearer {token}",
            "Idempotency-Key": "idem-quota-monthly-exceeded",
        },
        json={"product_id": str(p3)},
    )
    assert monthly_blocked.status_code == 429
    assert monthly_blocked.json()["error"]["code"] == "TRYON_MONTHLY_QUOTA_EXCEEDED"


async def test_automatic_quota_refund_on_failures_safety_reject_and_queued_cancel(
    ctx: Faz7TestContext,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """F7-3 & F7-6: With daily_limit=1, queued cancel, bad image, timeout, and NSFW all refund."""
    monkeypatch.setattr(settings, "tryon_daily_limit", 1)
    token, user_id, _ = await _create_user_and_photo(ctx, email="refund_guarantee@example.com")

    # 1. Cancel while in `queued` state -> full refund
    p_cancel = await _insert_product(ctx, slug="refund-queued-cancel")
    ctx.dispatcher.auto_start = False
    r1 = await ctx.client.post(
        "/api/v1/try-on",
        headers={"Authorization": f"Bearer {token}", "Idempotency-Key": "idem-refund-queued-1"},
        json={"product_id": str(p_cancel)},
    )
    assert r1.status_code == 202
    c1 = await ctx.client.post(
        f"/api/v1/try-on/{r1.json()['job_id']}/cancel",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert c1.status_code == 200
    assert (await ctx.quota.get_usage(user_id))[0] == 0
    ctx.dispatcher.auto_start = True

    # 2. Preprocessing error (corrupt garment bytes) -> full refund
    bad_url = "https://cdn.dsmcdn.com/ty100/corrupt.jpg"
    ctx.fetcher.override_bytes_by_url[bad_url] = b"NOT_AN_IMAGE_PAYLOAD"
    p_corrupt = await _insert_product(ctx, slug="refund-preproc", image_url=bad_url)
    r2 = await ctx.client.post(
        "/api/v1/try-on",
        headers={"Authorization": f"Bearer {token}", "Idempotency-Key": "idem-refund-preproc-2"},
        json={"product_id": str(p_corrupt)},
    )
    assert r2.status_code == 202
    await ctx.dispatcher.wait_all()
    assert (await ctx.quota.get_usage(user_id))[0] == 0

    # 3. Provider hard timeout -> full refund
    ctx.dispatcher._worker_config = TryOnWorkerConfig(
        queue_name="vton",
        hard_timeout_seconds=0.08,
        max_retries=0,
        poll_interval_seconds=0.02,
    )
    ctx.provider.simulated_delay_seconds = 0.30
    p_timeout = await _insert_product(ctx, slug="refund-timeout")
    r3 = await ctx.client.post(
        "/api/v1/try-on",
        headers={"Authorization": f"Bearer {token}", "Idempotency-Key": "idem-refund-timeout-3"},
        json={"product_id": str(p_timeout)},
    )
    assert r3.status_code == 202
    await ctx.dispatcher.wait_all()
    assert (await ctx.quota.get_usage(user_id))[0] == 0

    # Restore normal worker speed
    ctx.provider.simulated_delay_seconds = 0.01
    ctx.dispatcher._worker_config = TryOnWorkerConfig(
        queue_name="vton",
        hard_timeout_seconds=90.0,
        max_retries=1,
        retry_backoff_base_seconds=0.01,
        poll_interval_seconds=0.01,
    )

    # 4. Output safety filter NSFW rejection (skin-tone saturated frame) -> full refund & unstored
    nsfw_arr = np.full((640, 480, 3), (212, 152, 128), dtype=np.uint8)
    nsfw_arr[0:30, :, :] = (40, 40, 40)  # non-zero variance so it hits NSFW check, not blank check
    nsfw_buf = io.BytesIO()
    Image.fromarray(nsfw_arr, mode="RGB").save(nsfw_buf, format="WEBP")
    ctx.provider.custom_output_bytes = nsfw_buf.getvalue()

    p_nsfw = await _insert_product(ctx, slug="refund-nsfw")
    r4 = await ctx.client.post(
        "/api/v1/try-on",
        headers={"Authorization": f"Bearer {token}", "Idempotency-Key": "idem-refund-nsfw-4"},
        json={"product_id": str(p_nsfw)},
    )
    assert r4.status_code == 202
    await ctx.dispatcher.wait_all()
    nsfw_job = await ctx.client.get(
        f"/api/v1/try-on/{r4.json()['job_id']}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert nsfw_job.json()["status"] == "failed"
    assert nsfw_job.json()["error_code"] == "TRYON_OUTPUT_NSFW_REJECTED"
    assert nsfw_job.json()["result_object_key"] is None
    assert (await ctx.quota.get_usage(user_id))[0] == 0

    # 5. Valid request still succeeds with daily_limit=1 because all 4 failures refunded!
    ctx.provider.custom_output_bytes = None
    p_valid = await _insert_product(ctx, slug="refund-then-success")
    r5 = await ctx.client.post(
        "/api/v1/try-on",
        headers={"Authorization": f"Bearer {token}", "Idempotency-Key": "idem-refund-valid-5"},
        json={"product_id": str(p_valid)},
    )
    assert r5.status_code == 202
    await ctx.dispatcher.wait_all()
    ok_job = await ctx.client.get(
        f"/api/v1/try-on/{r5.json()['job_id']}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert ok_job.json()["status"] == "done"
    assert (await ctx.quota.get_usage(user_id))[0] == 1

    # Verify cost_ledger net delta == +1 across 5 reserves, 4 refunds, 1 commit
    async with ctx.session_maker() as session:
        net_delta = (
            await session.execute(
                select(func.sum(CostLedgerEntry.delta_units)).where(
                    CostLedgerEntry.user_id == user_id
                )
            )
        ).scalar_one()
        refund_count = (
            await session.execute(
                select(func.count(CostLedgerEntry.id)).where(
                    CostLedgerEntry.user_id == user_id,
                    CostLedgerEntry.entry_type == "refund",
                )
            )
        ).scalar_one()
        assert int(net_delta) == 1
        assert int(refund_count) == 4


async def test_30_day_deduplication_cache_hit_zero_quota_and_watermark_ttl(
    ctx: Faz7TestContext,
) -> None:
    """F7-2, F7-4, F7-5, F7-6: (photo, product) dedup cache, AI badge/XMP, 30d TTL, cascade."""
    token, user_id, _ = await _create_user_and_photo(ctx, email="dedup_ttl@example.com")
    product_id = await _insert_product(
        ctx,
        slug="dedup-dress",
        category="Elbise",
        title="Zümrüt Yeşili Midi Elbise",
    )

    first = await ctx.client.post(
        "/api/v1/try-on",
        headers={"Authorization": f"Bearer {token}", "Idempotency-Key": "idem-dedup-first-001"},
        json={"product_id": str(product_id)},
    )
    assert first.status_code == 202
    first_job_id = first.json()["job_id"]
    await ctx.dispatcher.wait_all()
    assert ctx.provider.submit_calls == 1
    assert (await ctx.quota.get_usage(user_id))[0] == 1

    # Second call with a DIFFERENT Idempotency-Key for same (photo, product) hits 30d cache!
    second = await ctx.client.post(
        "/api/v1/try-on",
        headers={"Authorization": f"Bearer {token}", "Idempotency-Key": "idem-dedup-second-002"},
        json={"product_id": str(product_id)},
    )
    assert second.status_code == 202
    second_body = second.json()
    assert second_body["cached"] is True
    assert second_body["status"] == "done"
    assert second_body["job_id"] == first_job_id
    assert second_body["disclaimer_tr"] == TRYON_DISCLAIMER_TR
    assert second_body["result_object_key"] == f"tryon/{user_id}/{first_job_id}.webp"
    assert str(second_body["result_presigned_url"]).startswith("https://private.styloai.internal/")
    # Zero extra GPU invocation and zero extra quota deduction!
    assert ctx.provider.submit_calls == 1
    assert (await ctx.quota.get_usage(user_id))[0] == 1

    # Verify stored WebP has stripped EXIF, embedded C2PA/XMP trainedAlgorithmicMedia, & watermark
    result_key = second_body["result_object_key"]
    out_bytes = await ctx.storage.get_private_object_bytes(
        requesting_user_id=user_id,
        object_key=result_key,
    )
    with Image.open(io.BytesIO(out_bytes)) as out_img:
        assert len(out_img.getexif()) == 0
        xmp_raw = out_img.info.get("xmp", b"")
        xmp_text = xmp_raw.decode("utf-8") if isinstance(xmp_raw, bytes) else str(xmp_raw)
        assert "trainedAlgorithmicMedia" in xmp_text
        # Bottom-right corner contains the high-contrast forest-green badge pixels
        w, h = out_img.size
        br_crop = np.asarray(out_img.crop((w - 180, h - 55, w - 10, h - 10)))
        assert float(np.std(br_crop)) > 15.0

    # Verify 30-day TTL lifecycle sweep keeps fresh artifact (<30d) and purges expired (>30d)
    async with ctx.session_maker() as session:
        kept = await purge_expired_tryon_artifacts(
            session,
            storage=ctx.storage,
            now=datetime.now(UTC) + timedelta(days=10),
        )
        assert kept == 0
        assert await ctx.storage.object_exists(result_key) is True

        purged = await purge_expired_tryon_artifacts(
            session,
            storage=ctx.storage,
            now=datetime.now(UTC) + timedelta(days=31),
        )
        assert purged == 1
        assert await ctx.storage.object_exists(result_key) is False

    # Produce another output and verify deleting user's body photo purges all tryon/{uid}/*
    p2 = await _insert_product(ctx, slug="cascade-jacket", category="Ceket", title="Keten Ceket")
    third = await ctx.client.post(
        "/api/v1/try-on",
        headers={"Authorization": f"Bearer {token}", "Idempotency-Key": "idem-cascade-del-003"},
        json={"product_id": str(p2)},
    )
    await ctx.dispatcher.wait_all()
    third_key = f"tryon/{user_id}/{third.json()['job_id']}.webp"
    assert await ctx.storage.object_exists(third_key) is True

    del_resp = await ctx.client.delete(
        "/api/v1/users/body-photo",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert del_resp.status_code == 204
    assert await ctx.storage.object_exists(third_key) is False


async def test_ai_content_reporting_pii_redaction_quality_flag_and_idor(
    ctx: Faz7TestContext,
) -> None:
    """F7-7 & F7-8: Google Play AI report endpoint, zero-PII sanitization, auto-flag, and IDOR."""
    faulty_product_id = await _insert_product(
        ctx,
        slug="faulty-garment",
        category="Tişört",
        title="Baskılı Pamuklu Tişört",
    )

    tokens_and_jobs: list[tuple[str, uuid.UUID, str]] = []
    for idx in range(3):
        tok, uid, _ = await _create_user_and_photo(ctx, email=f"reporter{idx}@example.com")
        create_resp = await ctx.client.post(
            "/api/v1/try-on",
            headers={
                "Authorization": f"Bearer {tok}",
                "Idempotency-Key": f"idem-report-user-{idx:03d}",
            },
            json={"product_id": str(faulty_product_id)},
        )
        assert create_resp.status_code == 202
        await ctx.dispatcher.wait_all()
        tokens_and_jobs.append((tok, uid, create_resp.json()["job_id"]))

    tok0, uid0, job0 = tokens_and_jobs[0]
    tok1, _, job1 = tokens_and_jobs[1]
    tok2, _, job2 = tokens_and_jobs[2]

    # IDOR checks: User 1 cannot GET, CANCEL, STREAM, REPORT, or read private object of User 0
    for method, path, body in (
        ("GET", f"/api/v1/try-on/{job0}", None),
        ("POST", f"/api/v1/try-on/{job0}/cancel", None),
        ("GET", f"/api/v1/try-on/{job0}/events", None),
        ("POST", f"/api/v1/try-on/{job0}/report", {"reason": "distorted"}),
        ("GET", f"/api/v1/users/objects/tryon/{uid0}/{job0}.webp", None),
    ):
        idor_resp = await ctx.client.request(
            method,
            path,
            headers={"Authorization": f"Bearer {tok1}"},
            json=body,
        )
        assert idor_resp.status_code == 403, (method, path, idor_resp.text)

    # Non-existent job returns 404
    not_found = await ctx.client.get(
        f"/api/v1/try-on/{uuid.uuid4()}",
        headers={"Authorization": f"Bearer {tok0}"},
    )
    assert not_found.status_code == 404

    # Report 1 includes accidental PII (email + phone) -> stored sanitized & not yet flagged (1/3)
    rep1 = await ctx.client.post(
        f"/api/v1/try-on/{job0}/report",
        headers={"Authorization": f"Bearer {tok0}"},
        json={
            "reason": "distorted",
            "description": "Kollar bozuk çıktı bana yazın reporter0@example.com +905551234567",
        },
    )
    assert rep1.status_code == 201
    assert rep1.json()["product_flagged_for_review"] is False

    # Duplicate report on same job by same user returns 409
    dup_rep = await ctx.client.post(
        f"/api/v1/try-on/{job0}/report",
        headers={"Authorization": f"Bearer {tok0}"},
        json={"reason": "other"},
    )
    assert dup_rep.status_code == 409

    # Report 2 -> count 2/3, still False
    rep2 = await ctx.client.post(
        f"/api/v1/try-on/{job1}/report",
        headers={"Authorization": f"Bearer {tok1}"},
        json={"reason": "wrong_garment", "description": "Farklı yaka kesimi göründü"},
    )
    assert rep2.status_code == 201
    assert rep2.json()["product_flagged_for_review"] is False

    # Report 3 -> crosses threshold (3/3) and flags product for quality review!
    rep3 = await ctx.client.post(
        f"/api/v1/try-on/{job2}/report",
        headers={"Authorization": f"Bearer {tok2}"},
        json={"reason": "inappropriate"},
    )
    assert rep3.status_code == 201
    assert rep3.json()["product_flagged_for_review"] is True

    async with ctx.session_maker() as session:
        stored_rep = (
            await session.execute(
                select(TryOnReport).where(TryOnReport.id == uuid.UUID(rep1.json()["report_id"]))
            )
        ).scalar_one()
        assert "reporter0@example.com" not in (stored_rep.description_sanitized or "")
        assert "5551234567" not in (stored_rep.description_sanitized or "")
        assert str(uid0) != stored_rep.reporter_hash

        qflag = (
            await session.execute(select(TryOnProductQualityFlag))
        ).scalar_one()
        assert qflag.report_count == 3
        assert qflag.flagged_for_review is True


async def test_ten_diverse_garment_trials_quality_watermark_and_cost_benchmark(
    ctx: Faz7TestContext,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """F7-8: Execute 10 diverse VTON trials verifying output quality, AI watermark, and ledger."""
    monkeypatch.setattr(settings, "tryon_daily_limit", 15)
    monkeypatch.setattr(settings, "tryon_monthly_limit", 50)
    token, user_id, _ = await _create_user_and_photo(ctx, email="benchmark10@example.com")

    catalog = [
        ("bench-01", "Gömlek", "Beyaz Oxford Gömlek", "upper_body"),
        ("bench-02", "Ceket", "Kruvaze keten Blazer Ceket", "upper_body"),
        ("bench-03", "Kazak", "Merinos Yün Triko Kazak", "upper_body"),
        ("bench-04", "Tişört", "Bisiklet Yaka Pamuk Tişört", "upper_body"),
        ("bench-05", "Pantolon", "Yüksek Bel Düz Paça Jean", "lower_body"),
        ("bench-06", "Etek", "Pileli Saten Midi Etek", "lower_body"),
        ("bench-07", "Pantolon", "Geniş Paça Keten Pantolon", "lower_body"),
        ("bench-08", "Elbise", "Keten Kruvaze Midi Elbise", "dresses"),
        ("bench-09", "Elbise", "Uzun Kollu Şifon Abiye Elbise", "dresses"),
        ("bench-10", "Tulum", "Kemerli Denim Tulum", "dresses"),
    ]

    for idx, (slug, cat, title, expected_vton_cat) in enumerate(catalog, start=1):
        pid = await _insert_product(ctx, slug=slug, category=cat, title=title)
        resp = await ctx.client.post(
            "/api/v1/try-on",
            headers={
                "Authorization": f"Bearer {token}",
                "Idempotency-Key": f"idem-bench10-trial-{idx:02d}",
            },
            json={"product_id": str(pid)},
        )
        assert resp.status_code == 202
        await ctx.dispatcher.wait_all()

        job_resp = await ctx.client.get(
            f"/api/v1/try-on/{resp.json()['job_id']}",
            headers={"Authorization": f"Bearer {token}"},
        )
        body = job_resp.json()
        assert body["status"] == "done"
        assert body["garment_category"] == expected_vton_cat
        assert body["cost_units"] == 1
        assert body["disclaimer_tr"] == TRYON_DISCLAIMER_TR

        out_bytes = await ctx.storage.get_private_object_bytes(
            requesting_user_id=user_id,
            object_key=body["result_object_key"],
        )
        with Image.open(io.BytesIO(out_bytes)) as img:
            assert img.size == (640, 960)
            assert len(img.getexif()) == 0
            assert b"trainedAlgorithmicMedia" in bytes(img.info.get("xmp", b""))

    daily_used, monthly_used, active_lock = await ctx.quota.get_usage(user_id)
    assert daily_used == 10
    assert monthly_used == 10
    assert active_lock is None
