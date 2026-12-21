"""F6-8: Integration and unit tests for Faz 6 Virtual Try-On pipeline."""

import asyncio
import hashlib
import io
import json
import uuid
from collections.abc import AsyncGenerator

import httpx
import pytest
from httpx import ASGITransport, AsyncClient
from PIL import Image
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.ai_engine.tryon.base import (
    FakeTryOnProvider,
    FalFashnManagedTryOnProvider,
    TryOnProviderTransientError,
    TryOnSubmission,
    get_tryon_provider,
)
from app.core.config import settings
from app.core.errors import AppError
from app.db.base import Base
from app.db.session import get_db_session
from app.main import create_app
from app.models.body import BodyPhoto
from app.models.product import Product
from app.models.tryon import TryOnJob
from app.services.notifications import ConsoleSmsProvider, get_sms_provider
from app.services.photo_pipeline import detect_magic_image_format
from app.services.rate_limit import InMemoryRateLimiter, get_rate_limiter
from app.services.storage import (
    EncryptedMemoryObjectStorage,
    InMemoryPhotoArtifactCache,
    generate_body_photo_object_key,
    get_object_storage,
    get_photo_cache,
)
from app.services.tryon.events import InMemoryTryOnEventBus, get_tryon_event_bus
from app.services.tryon.garment_preprocessor import (
    HttpxSafeGarmentImageFetcher,
    preprocess_garment_image_bytes,
)
from app.services.tryon.state_machine import (
    InvalidTryOnTransitionError,
    transition_tryon_job_state,
)
from app.services.tryon.worker import (
    InProcessTryOnJobDispatcher,
    TryOnWorkerConfig,
    get_tryon_dispatcher,
)
from app.services.tryon_quota import InMemoryTryOnQuotaService, get_tryon_quota_service


def _make_test_image_bytes(
    *,
    width: int = 640,
    height: int = 960,
    bg_rgb: tuple[int, int, int] = (248, 248, 246),
    fg_rgb: tuple[int, int, int] = (27, 67, 50),
    fmt: str = "JPEG",
    include_exif: bool = False,
) -> bytes:
    img = Image.new("RGB", (width, height), color=bg_rgb)
    x0, y0 = width // 4, height // 5
    x1, y1 = (width * 3) // 4, (height * 4) // 5
    fg = Image.new("RGB", (x1 - x0, y1 - y0), color=fg_rgb)
    img.paste(fg, (x0, y0))

    buf = io.BytesIO()
    if include_exif and fmt.upper() == "JPEG":
        exif = Image.Exif()
        exif[0x010F] = "TestCameraMaker"
        img.save(buf, format=fmt, quality=90, exif=exif.tobytes())
    else:
        img.save(buf, format=fmt, quality=90)
    return buf.getvalue()


class StubGarmentImageFetcher:
    def __init__(self, image_bytes: bytes | None = None) -> None:
        self._bytes = image_bytes or _make_test_image_bytes(width=1400, height=1600, fmt="JPEG")
        self.requested_urls: list[str] = []

    async def fetch_image_bytes(self, url: str) -> bytes:
        self.requested_urls.append(url)
        return self._bytes


class Faz6TestContext:
    def __init__(
        self,
        *,
        client: AsyncClient,
        session_maker: async_sessionmaker[AsyncSession],
        storage: EncryptedMemoryObjectStorage,
        provider: FakeTryOnProvider,
        event_bus: InMemoryTryOnEventBus,
        dispatcher: InProcessTryOnJobDispatcher,
        image_fetcher: StubGarmentImageFetcher,
    ) -> None:
        self.client = client
        self.session_maker = session_maker
        self.storage = storage
        self.provider = provider
        self.event_bus = event_bus
        self.dispatcher = dispatcher
        self.image_fetcher = image_fetcher


@pytest.fixture
async def ctx() -> AsyncGenerator[Faz6TestContext, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    storage = EncryptedMemoryObjectStorage(bucket_name="styloai-test-private")
    photo_cache = InMemoryPhotoArtifactCache()
    provider = FakeTryOnProvider(poll_steps_before_ready=1, simulated_delay_seconds=0.01)
    event_bus = InMemoryTryOnEventBus()
    quota_service = InMemoryTryOnQuotaService()
    image_fetcher = StubGarmentImageFetcher()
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
        image_fetcher=image_fetcher,
        event_bus=event_bus,
        quota_service=quota_service,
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
    app.dependency_overrides[get_tryon_dispatcher] = lambda: dispatcher
    app.dependency_overrides[get_tryon_quota_service] = lambda: quota_service
    app.dependency_overrides[get_rate_limiter] = lambda: InMemoryRateLimiter()
    app.dependency_overrides[get_sms_provider] = lambda: ConsoleSmsProvider()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield Faz6TestContext(
            client=client,
            session_maker=session_maker,
            storage=storage,
            provider=provider,
            event_bus=event_bus,
            dispatcher=dispatcher,
            image_fetcher=image_fetcher,
        )
        await dispatcher.wait_all()

    await engine.dispose()


async def _register_user_with_photo_and_product(
    ctx: Faz6TestContext,
    *,
    email: str = "faz6@example.com",
    grant_photo_consent: bool = True,
    grant_abroad_ai_consent: bool = True,
    product_category: str = "Elbise",
    product_title: str = "Keten Midi Elbise",
    image_url: str | None = "https://cdn.dsmcdn.com/ty100/product/keten-elbise.jpg",
) -> tuple[str, uuid.UUID, uuid.UUID, uuid.UUID]:
    consents = [
        {"type": "kvkk_aydinlatma", "version": "v1.0", "granted": True},
        {"type": "acik_riza_foto", "version": "v1.0", "granted": grant_photo_consent},
        {"type": "yurtdisi_aktarim_ai", "version": "v1.0", "granted": grant_abroad_ai_consent},
    ]
    reg_resp = await ctx.client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Ayşe",
            "last_name": "Yılmaz",
            "email": email,
            "password": "StrongPassword123!",
            "birth_year": 1999,
            "is_adult_confirmed": True,
            "consents": consents,
        },
    )
    assert reg_resp.status_code == 201, reg_resp.text
    access_token = reg_resp.json()["access_token"]

    me_resp = await ctx.client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert me_resp.status_code == 200
    user_id = uuid.UUID(me_resp.json()["id"])

    person_webp = _make_test_image_bytes(width=640, height=960, fmt="WEBP")
    photo_key = generate_body_photo_object_key(user_id)
    await ctx.storage.put_private_object(
        object_key=photo_key,
        data=person_webp,
        content_type="image/webp",
    )

    async with ctx.session_maker() as session:
        body_photo = BodyPhoto(
            user_id=user_id,
            object_key=photo_key,
            width=640,
            height=960,
            size_bytes=len(person_webp),
            content_type="image/webp",
            sha256=hashlib.sha256(person_webp).hexdigest(),
        )
        product = Product(
            product_hash=hashlib.sha256(f"{email}:{product_title}".encode()).hexdigest(),
            created_by_user_id=user_id,
            normalized_url="https://www.trendyol.com/marka/urun-p-12345",
            title=product_title,
            brand="StyloBrand",
            category=product_category,
            image_url=image_url,
            source="link_jsonld",
            confidence=0.95,
        )
        session.add_all([body_photo, product])
        await session.commit()
        await session.refresh(body_photo)
        await session.refresh(product)
        photo_id = body_photo.id
        prod_id = product.id

    return access_token, user_id, photo_id, prod_id


def _parse_sse_events(raw_stream_text: str) -> list[tuple[str, dict[str, object]]]:
    events: list[tuple[str, dict[str, object]]] = []
    for block in raw_stream_text.strip().split("\n\n"):
        if not block.strip():
            continue
        ev_name = "message"
        data_str = "{}"
        for line in block.splitlines():
            if line.startswith("event:"):
                ev_name = line.split(":", 1)[1].strip()
            elif line.startswith("data:"):
                data_str = line.split(":", 1)[1].strip()
        events.append((ev_name, json.loads(data_str)))
    return events


async def test_e2e_tryon_pipeline_sse_completed_and_idempotency(ctx: Faz6TestContext) -> None:
    token, user_id, photo_id, product_id = await _register_user_with_photo_and_product(ctx)
    headers = {
        "Authorization": f"Bearer {token}",
        "Idempotency-Key": "idem-faz6-happy-0001",
    }

    create_resp = await ctx.client.post(
        "/api/v1/try-on",
        headers=headers,
        json={"product_id": str(product_id)},
    )
    assert create_resp.status_code == 202, create_resp.text
    created = create_resp.json()
    job_id = created["job_id"]
    assert created["garment_category"] == "dresses"
    assert created["body_photo_id"] == str(photo_id)

    # Stream SSE progress until terminal `completed` event
    sse_resp = await ctx.client.get(
        f"/api/v1/try-on/{job_id}/events",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert sse_resp.status_code == 200
    assert sse_resp.headers["content-type"].startswith("text/event-stream")

    parsed_events = _parse_sse_events(sse_resp.text)
    event_names = [name for name, _ in parsed_events if name != "ping"]
    stages_seen = [str(payload["stage"]) for name, payload in parsed_events if name != "ping"]

    assert event_names[-1] == "completed"
    assert stages_seen == [
        "queued",
        "preprocessing",
        "parsing_garment",
        "fitting",
        "postprocessing",
        "done",
    ]
    completed_payload = parsed_events[-1][1]
    assert str(completed_payload["result_presigned_url"]).startswith(
        "https://private.styloai.internal/"
    )
    assert completed_payload["expires_in_seconds"] == 900

    # Verify GET /api/v1/try-on/{job_id} and private encrypted storage artifact
    status_resp = await ctx.client.get(
        f"/api/v1/try-on/{job_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert status_resp.status_code == 200
    status_body = status_resp.json()
    assert status_body["status"] == "done"
    assert status_body["stage"] == "done"
    assert status_body["cost_units"] == 1
    assert status_body["duration_ms"] is not None
    result_key = status_body["result_object_key"]
    assert result_key == f"tryon/{user_id}/{job_id}.webp"

    stored_bytes = await ctx.storage.get_private_object_bytes(
        requesting_user_id=user_id,
        object_key=result_key,
    )
    assert detect_magic_image_format(stored_bytes) == "webp"

    # Idempotent replay returns exact same job without re-invoking provider
    submit_count_before = ctx.provider.submit_calls
    dup_resp = await ctx.client.post(
        "/api/v1/try-on",
        headers=headers,
        json={"product_id": str(product_id)},
    )
    assert dup_resp.status_code == 202
    assert dup_resp.json()["job_id"] == job_id
    assert ctx.provider.submit_calls == submit_count_before

    # Missing Idempotency-Key returns 400
    missing_idem = await ctx.client.post(
        "/api/v1/try-on",
        headers={"Authorization": f"Bearer {token}"},
        json={"product_id": str(product_id)},
    )
    assert missing_idem.status_code == 400
    assert missing_idem.json()["error"]["code"] == "MISSING_IDEMPOTENCY_KEY"


@pytest.mark.parametrize(
    ("photo_consent", "abroad_consent", "expected_missing"),
    [
        (False, True, ["acik_riza_foto"]),
        (True, False, ["yurtdisi_aktarim_ai"]),
        (False, False, ["acik_riza_foto", "yurtdisi_aktarim_ai"]),
    ],
)
async def test_missing_consents_rejected_with_403_before_queue(
    ctx: Faz6TestContext,
    photo_consent: bool,
    abroad_consent: bool,
    expected_missing: list[str],
) -> None:
    token, _, _, product_id = await _register_user_with_photo_and_product(
        ctx,
        email=f"noconsent_{photo_consent}_{abroad_consent}@example.com",
        grant_photo_consent=photo_consent,
        grant_abroad_ai_consent=abroad_consent,
    )
    resp = await ctx.client.post(
        "/api/v1/try-on",
        headers={
            "Authorization": f"Bearer {token}",
            "Idempotency-Key": "idem-consent-check-01",
        },
        json={"product_id": str(product_id)},
    )
    assert resp.status_code == 403
    err = resp.json()["error"]
    assert err["code"] == "CONSENT_REQUIRED"
    assert err["missing_fields"] == expected_missing
    assert ctx.provider.submit_calls == 0


@pytest.mark.parametrize(
    ("bad_category", "bad_title"),
    [
        ("Ayakkabı", "Beyaz Deri Sneaker"),
        ("Çanta", "Siyah Omuz Çantası"),
        ("Takı & Mücevher", "14 Ayar Altın Kolye"),
        ("Kozmetik", "Nemlendirici Yüz Serumu"),
    ],
)
async def test_unsupported_garment_categories_rejected_with_422_before_queue(
    ctx: Faz6TestContext,
    bad_category: str,
    bad_title: str,
) -> None:
    token, _, _, product_id = await _register_user_with_photo_and_product(
        ctx,
        email=f"cat_{hashlib.md5(bad_title.encode()).hexdigest()[:8]}@example.com",
        product_category=bad_category,
        product_title=bad_title,
    )
    resp = await ctx.client.post(
        "/api/v1/try-on",
        headers={
            "Authorization": f"Bearer {token}",
            "Idempotency-Key": f"idem-badcat-{hashlib.md5(bad_title.encode()).hexdigest()[:12]}",
        },
        json={"product_id": str(product_id)},
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "UNSUPPORTED_GARMENT_CATEGORY"
    assert ctx.provider.submit_calls == 0

    async with ctx.session_maker() as session:
        jobs = (await session.execute(select(TryOnJob))).scalars().all()
        assert jobs == []


async def test_atomic_state_machine_blocks_invalid_transitions(ctx: Faz6TestContext) -> None:
    _, user_id, photo_id, product_id = await _register_user_with_photo_and_product(
        ctx,
        email="statemachine@example.com",
    )
    async with ctx.session_maker() as session:
        job = TryOnJob(
            user_id=user_id,
            body_photo_id=photo_id,
            product_id=product_id,
            product_hash="a" * 64,
            garment_category="upper_body",
            idempotency_key="idem-sm-test-01",
            status="queued",
            stage="queued",
            provider_name="fake_vton",
        )
        session.add(job)
        await session.commit()
        job_id = job.id

        await transition_tryon_job_state(session, job_id=job_id, target_status="preprocessing")
        await transition_tryon_job_state(session, job_id=job_id, target_status="parsing_garment")
        await transition_tryon_job_state(session, job_id=job_id, target_status="fitting")
        await transition_tryon_job_state(session, job_id=job_id, target_status="postprocessing")
        done_job = await transition_tryon_job_state(session, job_id=job_id, target_status="done")
        assert done_job.status == "done"

        # Terminal states cannot transition to failed, cancelled, or backward stages
        for illegal_target in ("failed", "cancelled", "fitting"):
            with pytest.raises(InvalidTryOnTransitionError) as exc_info:
                await transition_tryon_job_state(
                    session,
                    job_id=job_id,
                    target_status=illegal_target,  # type: ignore[arg-type]
                )
            assert exc_info.value.status_code == 409


async def test_cancel_inflight_job_and_cross_user_isolation(ctx: Faz6TestContext) -> None:
    ctx.provider.simulated_delay_seconds = 0.25
    ctx.provider.poll_steps_before_ready = 5

    token_owner, _, _, product_id = await _register_user_with_photo_and_product(
        ctx,
        email="cancel_owner@example.com",
        product_category="Gömlek",
        product_title="Oversize Poplin Gömlek",
    )
    token_other, _, _, _ = await _register_user_with_photo_and_product(
        ctx,
        email="other_user@example.com",
    )

    create_resp = await ctx.client.post(
        "/api/v1/try-on",
        headers={
            "Authorization": f"Bearer {token_owner}",
            "Idempotency-Key": "idem-cancel-inflight-01",
        },
        json={"product_id": str(product_id)},
    )
    assert create_resp.status_code == 202
    job_id = create_resp.json()["job_id"]

    await asyncio.sleep(0.06)

    # Other user cannot inspect or cancel owner's job
    forbidden_resp = await ctx.client.post(
        f"/api/v1/try-on/{job_id}/cancel",
        headers={"Authorization": f"Bearer {token_other}"},
    )
    assert forbidden_resp.status_code == 403

    cancel_resp = await ctx.client.post(
        f"/api/v1/try-on/{job_id}/cancel",
        headers={"Authorization": f"Bearer {token_owner}"},
    )
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "cancelled"
    assert cancel_resp.json()["error_code"] == "TRYON_CANCELLED"

    sse_resp = await ctx.client.get(
        f"/api/v1/try-on/{job_id}/events",
        headers={"Authorization": f"Bearer {token_owner}"},
    )
    events = _parse_sse_events(sse_resp.text)
    non_ping = [(n, p) for n, p in events if n != "ping"]
    assert non_ping[-1][0] == "failed"
    assert non_ping[-1][1]["status"] == "cancelled"


async def test_single_exponential_backoff_retry_and_hard_timeout(
    ctx: Faz6TestContext,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 1. Transient 503 once -> succeeds on the 1 automatic retry
    ctx.provider.transient_submit_failures = 1
    token, _, _, product_id = await _register_user_with_photo_and_product(
        ctx,
        email="retry_and_timeout@example.com",
        product_category="Pantolon",
        product_title="Yüksek Bel Jean Pantolon",
    )

    retry_resp = await ctx.client.post(
        "/api/v1/try-on",
        headers={
            "Authorization": f"Bearer {token}",
            "Idempotency-Key": "idem-transient-retry-01",
        },
        json={"product_id": str(product_id)},
    )
    assert retry_resp.status_code == 202
    retry_job_id = retry_resp.json()["job_id"]

    await ctx.dispatcher.wait_all()
    assert ctx.provider.submit_calls == 2

    retry_status = await ctx.client.get(
        f"/api/v1/try-on/{retry_job_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert retry_status.json()["status"] == "done"
    assert retry_status.json()["garment_category"] == "lower_body"

    # 2. Hard timeout (simulated 90s cap scaled to 0.15s) + SSE ping heartbeat on a distinct product
    async with ctx.session_maker() as session:
        timeout_product = Product(
            product_hash=hashlib.sha256(b"faz6-hard-timeout-distinct-product").hexdigest(),
            normalized_url="https://www.trendyol.com/marka/timeout-ceket-p-99999",
            title="Oversize Yün Kaban",
            brand="StyloBrand",
            category="Kaban",
            image_url="https://cdn.dsmcdn.com/ty100/product/timeout-kaban.jpg",
            source="link_jsonld",
            confidence=0.95,
        )
        session.add(timeout_product)
        await session.commit()
        await session.refresh(timeout_product)
        timeout_product_id = timeout_product.id

    monkeypatch.setattr(settings, "tryon_sse_heartbeat_seconds", 0.05)
    ctx.dispatcher._worker_config = TryOnWorkerConfig(
        queue_name="vton",
        hard_timeout_seconds=0.15,
        max_retries=1,
        retry_backoff_base_seconds=0.01,
        poll_interval_seconds=0.05,
    )
    ctx.provider.simulated_delay_seconds = 0.40

    timeout_resp = await ctx.client.post(
        "/api/v1/try-on",
        headers={
            "Authorization": f"Bearer {token}",
            "Idempotency-Key": "idem-hard-timeout-90s-01",
        },
        json={"product_id": str(timeout_product_id)},
    )
    assert timeout_resp.status_code == 202
    timeout_job_id = timeout_resp.json()["job_id"]

    sse_resp = await ctx.client.get(
        f"/api/v1/try-on/{timeout_job_id}/events",
        headers={"Authorization": f"Bearer {token}"},
    )
    events = _parse_sse_events(sse_resp.text)
    event_types = [name for name, _ in events]
    assert "ping" in event_types
    assert event_types[-1] == "failed"
    assert events[-1][1]["error_code"] == "TRYON_TIMEOUT"

    final_status = await ctx.client.get(
        f"/api/v1/try-on/{timeout_job_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert final_status.json()["status"] == "failed"
    assert final_status.json()["error_code"] == "TRYON_TIMEOUT"


async def test_garment_preprocessor_exif_resize_magic_bytes_and_ssrf() -> None:
    # Rejects non-image magic bytes
    with pytest.raises(AppError) as bad_magic:
        preprocess_garment_image_bytes(
            b"<html>not an image</html>",
            garment_category="upper_body",
        )
    assert bad_magic.value.code == "INVALID_GARMENT_IMAGE"

    # Strips EXIF and caps >1024px garment image to 1024x1024 centered WebP
    oversized_jpeg = _make_test_image_bytes(
        width=1800,
        height=1300,
        fmt="JPEG",
        include_exif=True,
    )
    processed = preprocess_garment_image_bytes(
        oversized_jpeg,
        garment_category="upper_body",
    )
    assert processed.width == 1024
    assert processed.height == 1024
    assert detect_magic_image_format(processed.webp_bytes) == "webp"
    with Image.open(io.BytesIO(processed.webp_bytes)) as out_img:
        assert len(out_img.getexif()) == 0

    # SSRF protection blocks private DNS resolution for garment image URLs
    fetcher = HttpxSafeGarmentImageFetcher(
        dns_resolver=lambda _host, _port: ["10.0.0.42"],
        allowlist=["cdn.dsmcdn.com"],
    )
    with pytest.raises(AppError) as ssrf_exc:
        await fetcher.fetch_image_bytes("https://cdn.dsmcdn.com/ty1/garment.jpg")
    assert ssrf_exc.value.code == "SSRF_BLOCKED"


async def test_managed_fal_fashn_provider_contract_and_transient_error() -> None:
    out_webp = _make_test_image_bytes(width=512, height=768, fmt="WEBP")
    calls: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, str(request.url)))
        if request.method == "POST" and str(request.url).endswith("/tryon/v1.5"):
            payload = json.loads(request.content.decode("utf-8"))
            assert payload["model_image"].startswith("data:image/webp;base64,")
            assert payload["garment_image"].startswith("data:image/webp;base64,")
            assert payload["category"] == "one-pieces"
            return httpx.Response(200, json={"request_id": "fal_req_99"})
        if str(request.url).endswith("/requests/fal_req_99/status"):
            return httpx.Response(200, json={"status": "COMPLETED"})
        if str(request.url).endswith("/requests/fal_req_99"):
            return httpx.Response(
                200,
                json={"images": [{"url": "https://v3.fal.media/files/out.webp"}]},
            )
        if str(request.url) == "https://v3.fal.media/files/out.webp":
            return httpx.Response(200, content=out_webp)
        if request.method == "PUT" and str(request.url).endswith("/cancel"):
            return httpx.Response(200, json={"status": "CANCELLED"})
        return httpx.Response(503, json={"detail": "busy"})

    provider = FalFashnManagedTryOnProvider(
        api_key="test-commercial-key",
        transport=httpx.MockTransport(handler),
    )
    assert provider.commercial_license_verified is True

    submission = TryOnSubmission(
        job_id=uuid.uuid4(),
        person_image_bytes=out_webp,
        garment_image_bytes=out_webp,
        garment_category="dresses",
    )
    receipt = await provider.submit_tryon(submission)
    assert receipt.provider_job_id == "fal_req_99"

    res = await provider.fetch_result("fal_req_99")
    assert res.status == "succeeded"
    assert res.result_image_bytes == out_webp
    assert await provider.cancel_tryon("fal_req_99") is True

    failing_provider = FalFashnManagedTryOnProvider(
        api_key="test-commercial-key",
        transport=httpx.MockTransport(lambda _req: httpx.Response(503)),
    )
    with pytest.raises(TryOnProviderTransientError):
        await failing_provider.submit_tryon(submission)
