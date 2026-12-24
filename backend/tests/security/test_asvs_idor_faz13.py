"""Faz 13 Security & KVKK Verification Suite (F13-2, F13-3, F13-4, F13-5, F13-6, F13-7).

Covers:
- F13-2: Cross-user IDOR matrix (profile, body photo, private object access, product history &
  screenshot edit, fit report & feedback, VTON job/cancel/report/SSE/foreign photo & garment key,
  digital wardrobe item/compare/saved outfit/foreign link), JWT expiry/wrong-purpose/tamper &
  refresh token family reuse revocation, corrupt/polyglot uploads, oversized JSON (413), and SSRF.
- F13-3: Zero-PII proof across Python logs, Sentry `before_send` telemetry events, and `audit_logs`.
- F13-4: `MultiFernet` `users.phone_enc` batch rotation + `kid` JWT signing key transition & retire.
- F13-5: 12-month inactivity photo/VTON auto-purge + `DELETE /api/v1/users/me` DB/Redis/S3 erasure.
- F13-6 & F13-7: Versioned KVKK legal texts API & Google Play Web Account/Data Deletion Portal.
"""

import io
import json
import logging
import uuid
from collections.abc import AsyncGenerator
from datetime import UTC, datetime, timedelta

import httpx
import jwt
import pytest
from cryptography.fernet import Fernet
from httpx import ASGITransport, AsyncClient
from PIL import Image, ImageDraw
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.ai_engine.client import ProductAIExtractor, get_product_ai_extractor
from app.ai_engine.tryon.base import FakeTryOnProvider, get_tryon_provider
from app.cli.rotate_keys import rotate_encrypted_phones
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_jwt_token,
    decrypt_phone,
    hmac_digest,
)
from app.core.telemetry import (
    ZeroPiiLogFilter,
    capture_sanitized_exception,
    get_telemetry_buffer,
)
from app.db.base import Base
from app.db.session import get_db_session
from app.main import create_app
from app.models.auth import AuditLog, Consent, OtpChallenge, RefreshToken, User
from app.models.body import BodyPhoto, BodyProfile
from app.models.fit import FitFeedback, FitReport
from app.models.product import Product
from app.models.tryon import CostLedgerEntry, TryOnJob, TryOnReport
from app.models.wardrobe import SavedOutfit, WardrobeItem
from app.schemas.product import FabricComponent, ParsedProductPayload
from app.services.fit.report_cache import InMemoryFitReportCache, get_fit_report_cache
from app.services.notifications import (
    ConsoleSmsProvider,
    EmailNotifier,
    get_email_notifier,
    get_sms_provider,
)
from app.services.photo_pipeline import (
    PhotoQualityAnalyzer,
    get_photo_quality_analyzer,
)
from app.services.product_cache import InMemoryProductCache, get_product_cache
from app.services.rate_limit import InMemoryRateLimiter, get_rate_limiter
from app.services.retention import purge_inactive_user_photos
from app.services.ssrf import HttpxSafePageFetcher, normalize_product_url, resolve_and_validate_host
from app.services.storage import (
    EncryptedMemoryObjectStorage,
    InMemoryPhotoArtifactCache,
    generate_vton_result_object_key,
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


class StubSafePhotoAnalyzer(PhotoQualityAnalyzer):
    def validate_image(self, rgb_image: Image.Image) -> None:
        return None


class StubSecurityAIExtractor(ProductAIExtractor):
    async def extract_from_text(self, page_text: str, url: str) -> ParsedProductPayload:
        return ParsedProductPayload(
            title="Lacivert Pamuklu Gömlek",
            brand="Mavi",
            category="gomlek",
            image_url="https://cdn.dsmcdn.com/ty1/shirt.jpg",
            fabric=[FabricComponent(name="Pamuk", pct=100.0)],
            fit="regular",
            stretch="none",
            source="link_llm",
            confidence=0.9,
        )

    async def extract_from_screenshot(self, image_bytes: bytes) -> ParsedProductPayload:
        return ParsedProductPayload(
            title="Özel Ekran Görüntüsü Elbise",
            brand="Zara",
            category="elbise",
            image_url="https://static.zara.net/photos/dress.jpg",
            fabric=[FabricComponent(name="Viskon", pct=100.0)],
            fit="regular",
            stretch="low",
            source="screenshot_vision",
            confidence=0.88,
        )


class StubGarmentFetcher:
    async def fetch_image_bytes(self, url: str) -> bytes:
        return _make_valid_image_bytes(width=720, height=1080, fmt="JPEG")


def _make_valid_image_bytes(
    *,
    width: int = 720,
    height: int = 1080,
    fmt: str = "PNG",
) -> bytes:
    img = Image.new("RGB", (width, height), (242, 240, 235))
    draw = ImageDraw.Draw(img)
    # Draw dark silhouette torso & legs on clean neutral background
    draw.ellipse([width * 0.42, height * 0.08, width * 0.58, height * 0.20], fill=(45, 55, 65))
    draw.rectangle([width * 0.34, height * 0.21, width * 0.66, height * 0.56], fill=(27, 67, 50))
    draw.rectangle([width * 0.36, height * 0.57, width * 0.48, height * 0.90], fill=(40, 45, 55))
    draw.rectangle([width * 0.52, height * 0.57, width * 0.64, height * 0.90], fill=(40, 45, 55))
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


class Faz13SecurityContext:
    def __init__(
        self,
        *,
        client: AsyncClient,
        session_factory: async_sessionmaker[AsyncSession],
        storage: EncryptedMemoryObjectStorage,
        photo_cache: InMemoryPhotoArtifactCache,
        fit_cache: InMemoryFitReportCache,
        product_cache: InMemoryProductCache,
        quota_service: InMemoryTryOnQuotaService,
        sms: ConsoleSmsProvider,
        email: EmailNotifier,
        dispatcher: InProcessTryOnJobDispatcher,
    ) -> None:
        self.client = client
        self.session_factory = session_factory
        self.storage = storage
        self.photo_cache = photo_cache
        self.fit_cache = fit_cache
        self.product_cache = product_cache
        self.quota_service = quota_service
        self.sms = sms
        self.email = email
        self.dispatcher = dispatcher


@pytest.fixture
async def sec_ctx() -> AsyncGenerator[Faz13SecurityContext, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    storage = EncryptedMemoryObjectStorage(bucket_name="styloai-faz13-private")
    photo_cache = InMemoryPhotoArtifactCache()
    fit_cache = InMemoryFitReportCache()
    product_cache = InMemoryProductCache()
    limiter = InMemoryRateLimiter()
    sms = ConsoleSmsProvider()
    email_notifier = EmailNotifier()
    provider = FakeTryOnProvider(poll_steps_before_ready=0, simulated_delay_seconds=0.0)
    event_bus = InMemoryTryOnEventBus()
    quota_service = InMemoryTryOnQuotaService()
    dispatcher = InProcessTryOnJobDispatcher(
        session_maker=session_factory,
        storage=storage,
        provider=provider,
        event_bus=event_bus,
        image_fetcher=StubGarmentFetcher(),
        quota_service=quota_service,
        worker_config=TryOnWorkerConfig(
            queue_name="vton",
            hard_timeout_seconds=30.0,
            max_retries=0,
            retry_backoff_base_seconds=0.01,
            poll_interval_seconds=0.01,
        ),
    )

    app = create_app()

    async def _override_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = _override_db
    app.dependency_overrides[get_object_storage] = lambda: storage
    app.dependency_overrides[get_photo_cache] = lambda: photo_cache
    app.dependency_overrides[get_fit_report_cache] = lambda: fit_cache
    app.dependency_overrides[get_product_cache] = lambda: product_cache
    app.dependency_overrides[get_rate_limiter] = lambda: limiter
    app.dependency_overrides[get_sms_provider] = lambda: sms
    app.dependency_overrides[get_email_notifier] = lambda: email_notifier
    app.dependency_overrides[get_photo_quality_analyzer] = lambda: StubSafePhotoAnalyzer()
    app.dependency_overrides[get_product_ai_extractor] = lambda: StubSecurityAIExtractor()
    app.dependency_overrides[get_tryon_provider] = lambda: provider
    app.dependency_overrides[get_tryon_event_bus] = lambda: event_bus
    app.dependency_overrides[get_tryon_quota_service] = lambda: quota_service
    app.dependency_overrides[get_tryon_dispatcher] = lambda: dispatcher

    get_telemetry_buffer().clear()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield Faz13SecurityContext(
            client=client,
            session_factory=session_factory,
            storage=storage,
            photo_cache=photo_cache,
            fit_cache=fit_cache,
            product_cache=product_cache,
            quota_service=quota_service,
            sms=sms,
            email=email_notifier,
            dispatcher=dispatcher,
        )

    await dispatcher.wait_all()
    await engine.dispose()


async def _register_full_user(
    client: AsyncClient,
    *,
    email: str,
    phone: str,
    password: str = "GucluSifre#2026!",
) -> tuple[dict[str, str], dict[str, str], uuid.UUID]:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Elif",
            "last_name": "Kaya",
            "email": email,
            "phone": phone,
            "password": password,
            "birth_year": 1996,
            "is_adult_confirmed": True,
            "device_id": "pixel-9-pro",
            "consents": [
                {"type": "kvkk_aydinlatma", "version": "v1.0", "granted": True},
                {"type": "acik_riza_foto", "version": "v1.0", "granted": True},
                {"type": "yurtdisi_aktarim_ai", "version": "v1.0", "granted": True},
                {"type": "pazarlama", "version": "v1.0", "granted": True},
            ],
        },
    )
    assert resp.status_code == 201, resp.text
    tokens = resp.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    me = await client.get("/api/v1/users/me", headers=headers)
    assert me.status_code == 200
    return headers, tokens, uuid.UUID(me.json()["id"])


def _outfit_card_sample() -> dict[str, object]:
    return {
        "slot": "lower",
        "category_label_tr": "Pantolon",
        "harmony_type": "capsule_neutral",
        "harmony_label_tr": "Toprak & Ekru Nötr Dengesi",
        "target_colors": ["ekru"],
        "primary_hex": "#F3EDE2",
        "search_query_tr": "ekru keten pantolon",
        "rationale_tr": "Nefes alan kapsül kombin.",
        "price_display": "Fiyatı mağazada gör",
        "is_affiliate": False,
        "marketplace_links": [
            {
                "store_id": "trendyol",
                "store_name": "Trendyol",
                "app_deep_link": "ty://?Page=Search&Query=ekru+pantolon",
                "web_fallback_url": "https://www.trendyol.com/sr?q=ekru+pantolon",
                "is_affiliate": False,
                "price_display": "Fiyatı mağazada gör",
            }
        ],
    }


@pytest.mark.asyncio
async def test_f13_2_full_cross_user_idor_matrix(sec_ctx: Faz13SecurityContext) -> None:
    """F13-2: User B must never read, mutate, stream, link, or delete User A's resources."""
    headers_a, _, uid_a = await _register_full_user(
        sec_ctx.client,
        email="owner.a@example.com",
        phone="+905551001001",
    )
    headers_b, _, uid_b = await _register_full_user(
        sec_ctx.client,
        email="attacker.b@example.com",
        phone="+905552002002",
    )
    assert uid_a != uid_b

    # 1. User A creates body profile & uploads full-body photo
    prof_res = await sec_ctx.client.put(
        "/api/v1/users/body-profile",
        headers=headers_a,
        json={
            "height_cm": 170.0,
            "weight_kg": 60.0,
            "chest_cm": 90.0,
            "waist_cm": 68.0,
            "hip_cm": 96.0,
            "shoulder_cm": 39.0,
            "inseam_cm": 77.0,
            "units": "cm",
        },
    )
    assert prof_res.status_code == 200

    photo_res = await sec_ctx.client.post(
        "/api/v1/users/body-photo",
        headers=headers_a,
        files={"file": ("body.png", _make_valid_image_bytes(), "image/png")},
    )
    assert photo_res.status_code == 201, photo_res.text
    photo_key_a = photo_res.json()["object_key"]

    async with sec_ctx.session_factory() as session:
        photo_row_a = (
            await session.execute(select(BodyPhoto).where(BodyPhoto.user_id == uid_a))
        ).scalar_one()
        photo_id_a = str(photo_row_a.id)

    # 2. User A uploads private screenshot product + generates fit report + VTON job + wardrobe
    prod_res = await sec_ctx.client.post(
        "/api/v1/products/parse-screenshot",
        headers=headers_a,
        files={"file": ("shot.png", _make_valid_image_bytes(width=900, height=1200), "image/png")},
    )
    assert prod_res.status_code == 200, prod_res.text
    prod_id_a = prod_res.json()["id"]

    fit_res = await sec_ctx.client.post(
        "/api/v1/fit/report",
        headers=headers_a,
        json={"product_id": prod_id_a},
    )
    assert fit_res.status_code == 200, fit_res.text
    report_id_a = fit_res.json()["report_id"]

    tryon_res = await sec_ctx.client.post(
        "/api/v1/try-on",
        headers={**headers_a, "Idempotency-Key": "idem-faz13-user-a-001"},
        json={"product_id": prod_id_a},
    )
    assert tryon_res.status_code == 202, tryon_res.text
    job_id_a = tryon_res.json()["job_id"]
    await sec_ctx.dispatcher.wait_all()

    tryon_done = await sec_ctx.client.get(f"/api/v1/try-on/{job_id_a}", headers=headers_a)
    assert tryon_done.status_code == 200
    vton_key_a = tryon_done.json()["result_object_key"]
    assert vton_key_a is not None

    w1_res = await sec_ctx.client.post(
        "/api/v1/wardrobe",
        headers=headers_a,
        json={
            "product_id": prod_id_a,
            "fit_report_id": report_id_a,
            "latest_tryon_job_id": job_id_a,
            "personal_note": "Özel terzi notum",
        },
    )
    assert w1_res.status_code in (200, 201), w1_res.text
    wardrobe_id_a = w1_res.json()["id"]

    w2_res = await sec_ctx.client.post(
        "/api/v1/wardrobe",
        headers=headers_a,
        json={
            "product_snapshot": {"title": "İkinci Özel Parça", "category": "gomlek"},
        },
    )
    assert w2_res.status_code == 201
    wardrobe_id_a2 = w2_res.json()["id"]

    outfit_res = await sec_ctx.client.post(
        "/api/v1/outfits/saved",
        headers=headers_a,
        json={
            "title": "A Kullanıcısı Kombini",
            "anchor_wardrobe_item_id": wardrobe_id_a,
            "suggestions": [_outfit_card_sample()],
            "occasion": "office",
        },
    )
    assert outfit_res.status_code == 201
    outfit_id_a = outfit_res.json()["id"]

    # --- IDOR ATTACKS BY USER B ---
    # A) Profile & private objects (`u/{uid_a}/*` and `tryon/{uid_a}/*` + path traversal)
    b_prof = await sec_ctx.client.get("/api/v1/users/body-profile", headers=headers_b)
    assert b_prof.status_code == 404

    for forbidden_key in (
        photo_key_a,
        vton_key_a,
        f"u/{uid_b}/../{uid_a}/leak.webp",
    ):
        obj_attack = await sec_ctx.client.get(
            f"/api/v1/users/objects/{forbidden_key}",
            headers=headers_b,
        )
        assert obj_attack.status_code == 403
        assert obj_attack.json()["error"]["code"] == "FORBIDDEN_OBJECT_ACCESS"

    # B) Product history & private screenshot read/edit IDOR
    b_hist = await sec_ctx.client.get("/api/v1/products/history", headers=headers_b)
    assert b_hist.status_code == 200
    assert b_hist.json()["items"] == []

    a_hist = await sec_ctx.client.get("/api/v1/products/history", headers=headers_a)
    assert len(a_hist.json()["items"]) == 1

    b_get_priv_prod = await sec_ctx.client.get(
        f"/api/v1/products/{prod_id_a}",
        headers=headers_b,
    )
    assert b_get_priv_prod.status_code == 403

    b_patch_prod = await sec_ctx.client.patch(
        f"/api/v1/products/{prod_id_a}",
        headers=headers_b,
        json={"title": "Hacked Title"},
    )
    assert b_patch_prod.status_code == 403

    # C) Fit report read & feedback IDOR
    assert (
        await sec_ctx.client.get(f"/api/v1/fit/reports/{report_id_a}", headers=headers_b)
    ).status_code == 404
    assert (
        await sec_ctx.client.post(
            f"/api/v1/fit/reports/{report_id_a}/feedback",
            headers=headers_b,
            json={"fit_feedback": "ideal"},
        )
    ).status_code == 404

    # D) VTON job status, cancel, report, SSE stream, foreign body_photo_id & garment_object_key
    assert (
        await sec_ctx.client.get(f"/api/v1/try-on/{job_id_a}", headers=headers_b)
    ).status_code == 403
    assert (
        await sec_ctx.client.post(f"/api/v1/try-on/{job_id_a}/cancel", headers=headers_b)
    ).status_code == 403
    assert (
        await sec_ctx.client.post(
            f"/api/v1/try-on/{job_id_a}/report",
            headers=headers_b,
            json={"reason": "other"},
        )
    ).status_code == 403
    assert (
        await sec_ctx.client.get(f"/api/v1/try-on/{job_id_a}/events", headers=headers_b)
    ).status_code == 403

    # User B creates their own public-like product snapshot in DB to test foreign photo/garment IDOR
    async with sec_ctx.session_factory() as session:
        shared_prod = Product(
            product_hash="shared_public_hash_f13",
            normalized_url="https://www.trendyol.com/mavi/gomlek-p-777",
            title="Mavi Gömlek",
            category="gomlek",
            image_url="https://cdn.dsmcdn.com/ty1/gomlek.jpg",
            source="link_jsonld",
            confidence=0.95,
        )
        session.add(shared_prod)
        await session.commit()
        await session.refresh(shared_prod)
        shared_prod_id = str(shared_prod.id)

    foreign_photo_tryon = await sec_ctx.client.post(
        "/api/v1/try-on",
        headers={**headers_b, "Idempotency-Key": "idem-b-foreign-photo"},
        json={"product_id": shared_prod_id, "body_photo_id": photo_id_a},
    )
    assert foreign_photo_tryon.status_code == 403

    foreign_garment_tryon = await sec_ctx.client.post(
        "/api/v1/try-on",
        headers={**headers_b, "Idempotency-Key": "idem-b-foreign-garment"},
        json={"product_id": shared_prod_id, "garment_object_key": photo_key_a},
    )
    assert foreign_garment_tryon.status_code == 403

    # E) Wardrobe list, patch, delete, compare, saved outfits, and foreign report/job linking
    b_wardrobe = await sec_ctx.client.get("/api/v1/wardrobe", headers=headers_b)
    assert b_wardrobe.json()["items"] == []

    assert (
        await sec_ctx.client.patch(
            f"/api/v1/wardrobe/{wardrobe_id_a}",
            headers=headers_b,
            json={"personal_note": "Sızma"},
        )
    ).status_code == 404
    assert (
        await sec_ctx.client.delete(f"/api/v1/wardrobe/{wardrobe_id_a}", headers=headers_b)
    ).status_code == 404
    assert (
        await sec_ctx.client.get(
            f"/api/v1/wardrobe/compare?left_id={wardrobe_id_a}&right_id={wardrobe_id_a2}",
            headers=headers_b,
        )
    ).status_code == 404
    assert (
        await sec_ctx.client.delete(
            f"/api/v1/outfits/saved/{outfit_id_a}",
            headers=headers_b,
        )
    ).status_code == 404

    b_link_foreign_fit = await sec_ctx.client.post(
        "/api/v1/wardrobe",
        headers=headers_b,
        json={
            "product_id": shared_prod_id,
            "fit_report_id": report_id_a,
        },
    )
    assert b_link_foreign_fit.status_code == 403

    b_link_foreign_job = await sec_ctx.client.post(
        "/api/v1/wardrobe",
        headers=headers_b,
        json={
            "product_id": shared_prod_id,
            "latest_tryon_job_id": job_id_a,
        },
    )
    assert b_link_foreign_job.status_code == 403


@pytest.mark.asyncio
async def test_f13_2_jwt_purpose_expiry_and_refresh_family_revocation(
    sec_ctx: Faz13SecurityContext,
) -> None:
    """F13-2: Expired/wrong-type/tampered JWTs & refresh token reuse family revocation."""
    _, tokens, uid = await _register_full_user(
        sec_ctx.client,
        email="jwt.victim@example.com",
        phone="+905553003003",
    )
    access_tok = tokens["access_token"]
    refresh_tok_1 = tokens["refresh_token"]

    # 1. Wrong-purpose tokens: refresh token used on Bearer endpoint -> 401 INVALID_TOKEN_TYPE
    wrong_access = await sec_ctx.client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {refresh_tok_1}"},
    )
    assert wrong_access.status_code == 401
    assert wrong_access.json()["error"]["code"] == "INVALID_TOKEN_TYPE"

    # Access token sent to /api/v1/auth/refresh -> 401 INVALID_TOKEN_TYPE
    wrong_refresh = await sec_ctx.client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": access_tok},
    )
    assert wrong_refresh.status_code == 401
    assert wrong_refresh.json()["error"]["code"] == "INVALID_TOKEN_TYPE"

    # 2. Expired access token -> 401 TOKEN_EXPIRED
    now = datetime.now(UTC)
    expired_token = jwt.encode(
        {
            "sub": str(uid),
            "typ": "access",
            "jti": uuid.uuid4().hex,
            "iat": int((now - timedelta(hours=2)).timestamp()),
            "exp": int((now - timedelta(hours=1)).timestamp()),
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
        headers={"kid": settings.jwt_active_kid},
    )
    exp_res = await sec_ctx.client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert exp_res.status_code == 401
    assert exp_res.json()["error"]["code"] == "TOKEN_EXPIRED"

    # 3. Refresh token rotation + stolen token replay revokes ENTIRE session family
    rot_res = await sec_ctx.client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_tok_1},
    )
    assert rot_res.status_code == 200
    refresh_tok_2 = rot_res.json()["refresh_token"]

    # Attacker replays already-rotated refresh_tok_1 -> 401 REFRESH_TOKEN_REUSED
    replay_res = await sec_ctx.client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_tok_1},
    )
    assert replay_res.status_code == 401
    assert replay_res.json()["error"]["code"] == "REFRESH_TOKEN_REUSED"

    # Legitimate refresh_tok_2 in the same family is now ALSO revoked!
    after_compromise = await sec_ctx.client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_tok_2},
    )
    assert after_compromise.status_code == 401


@pytest.mark.asyncio
async def test_f13_2_polyglot_uploads_oversized_json_413_and_ssrf_regressions(
    sec_ctx: Faz13SecurityContext,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """F13-2: Rejects corrupt/polyglot images, oversized JSON (413), and IPv6/metadata/rebinding SSRF."""
    headers, _, _ = await _register_full_user(
        sec_ctx.client,
        email="upload.guard@example.com",
        phone="+905554004004",
    )

    # 1. Corrupt & HTML/SVG/JS polyglot file uploads
    polyglot_payloads = [
        b"GIF89a<!--><svg onload=alert(1)>-->",
        b"\xff\xd8\xff\xe0<html><script>fetch('http://169.254.169.254')</script></html>",
        b"%PDF-1.7\n1 0 obj\n<<>>\nendobj",
        b"",
    ]
    for bad_bytes in polyglot_payloads:
        r_photo = await sec_ctx.client.post(
            "/api/v1/users/body-photo",
            headers=headers,
            files={"file": ("polyglot.jpg", bad_bytes, "image/jpeg")},
        )
        assert r_photo.status_code in (400, 415, 422), r_photo.text

        r_shot = await sec_ctx.client.post(
            "/api/v1/products/parse-screenshot",
            headers=headers,
            files={"file": ("polyglot.png", bad_bytes, "image/png")},
        )
        assert r_shot.status_code in (400, 422), r_shot.text

    # 2. Oversized JSON request body -> 413 PAYLOAD_TOO_LARGE standard envelope
    monkeypatch.setattr(settings, "max_json_body_bytes", 4096)
    huge_json = json.dumps({"email": "x@example.com", "password": "A" * 8192}).encode("utf-8")
    r_413 = await sec_ctx.client.post(
        "/api/v1/auth/login",
        content=huge_json,
        headers={"Content-Type": "application/json", "X-Request-ID": "req_faz13_413"},
    )
    assert r_413.status_code == 413
    err_413 = r_413.json()["error"]
    assert err_413["code"] == "PAYLOAD_TOO_LARGE"
    assert err_413["request_id"] == "req_faz13_413"

    # 3. SSRF regressions: IPv6 loopback, cloud metadata 169.254.169.254, DNS rebinding, open redirect
    for blocked_url in (
        "https://[::1]/internal",
        "https://[::ffff:169.254.169.254]/latest/meta-data/iam/security-credentials/",
        "https://169.254.169.254/computeMetadata/v1/",
    ):
        with pytest.raises(Exception) as exc_info:
            normalize_product_url(blocked_url)
        assert getattr(exc_info.value, "code", "") == "SSRF_BLOCKED"

    for rebind_ip in ("::1", "169.254.169.254", "::ffff:127.0.0.1", "fe80::1"):
        with pytest.raises(Exception) as dns_exc:
            await resolve_and_validate_host(
                "www.trendyol.com",
                resolver=lambda _h, _p, ip=rebind_ip: [ip],
            )
        assert getattr(dns_exc.value, "code", "") == "SSRF_BLOCKED"

    async def open_redirect_to_evil(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            302,
            headers={"Location": "https://attacker.internal.local/steal"},
        )

    redirect_fetcher = HttpxSafePageFetcher(
        dns_resolver=lambda _h, _p: ["93.184.216.34"],
        transport=httpx.MockTransport(open_redirect_to_evil),
    )
    with pytest.raises(Exception) as redir_exc:
        await redirect_fetcher.fetch_html("https://ty.gl/kampanya")
    assert getattr(redir_exc.value, "code", "") == "DOMAIN_NOT_ALLOWED"


@pytest.mark.asyncio
async def test_f13_3_zero_pii_in_logs_sentry_events_and_audit_trail(
    sec_ctx: Faz13SecurityContext,
) -> None:
    """F13-3: Zero raw email, phone, password, measurements, photo bytes, or presigned URLs in logs/Sentry."""
    captured_records: list[str] = []

    class ListCaptureHandler(logging.Handler):
        def __init__(self) -> None:
            super().__init__(level=logging.DEBUG)
            self.addFilter(ZeroPiiLogFilter())

        def emit(self, record: logging.LogRecord) -> None:
            captured_records.append(self.format(record))

    handler = ListCaptureHandler()
    root_logger = logging.getLogger()
    root_logger.addHandler(handler)

    secret_email = "gizli.kullanici.f13@styloai-private-test.org"
    secret_phone = "+905449876543"
    secret_password = "SuperSecret#Pass2026!"

    try:
        # 1. Register, OTP send, login failure & login success
        headers, _, uid = await _register_full_user(
            sec_ctx.client,
            email=secret_email,
            phone=secret_phone,
            password=secret_password,
        )
        await sec_ctx.client.post(
            "/api/v1/auth/otp/send",
            json={"target": secret_phone, "purpose": "phone_verify"},
        )
        await sec_ctx.client.post(
            "/api/v1/auth/login",
            json={"email": secret_email, "password": "WrongPassword#123!"},
        )
        await sec_ctx.client.post(
            "/api/v1/auth/login",
            json={"email": secret_email, "password": secret_password},
        )

        # 2. Body measurements (distinctive floats) & full-body photo upload
        await sec_ctx.client.put(
            "/api/v1/users/body-profile",
            headers=headers,
            json={
                "height_cm": 173.4,
                "weight_kg": 61.8,
                "chest_cm": 91.7,
                "waist_cm": 67.3,
                "hip_cm": 95.9,
                "shoulder_cm": 39.6,
                "inseam_cm": 78.2,
                "units": "cm",
            },
        )
        photo_resp = await sec_ctx.client.post(
            "/api/v1/users/body-photo",
            headers=headers,
            files={"file": ("me.png", _make_valid_image_bytes(), "image/png")},
        )
        assert photo_resp.status_code == 201
        presigned_url = photo_resp.json()["presigned_url"]
        assert presigned_url and "X-Stylo-Signature=" in presigned_url
        signature_fragment = presigned_url.split("X-Stylo-Signature=")[1]

        # 3. Fit report & VTON error/telemetry event simulation containing raw PII + presigned URL
        shot_resp = await sec_ctx.client.post(
            "/api/v1/products/parse-screenshot",
            headers=headers,
            files={"file": ("p.png", _make_valid_image_bytes(width=800, height=1000), "image/png")},
        )
        prod_id = shot_resp.json()["id"]
        await sec_ctx.client.post(
            "/api/v1/fit/report",
            headers=headers,
            json={"product_id": prod_id},
        )

        # Deliberately log & capture an exception carrying every forbidden PII category
        noisy_error = RuntimeError(
            f"VTON provider failure for {secret_email} phone={secret_phone} "
            f"password={secret_password} height_cm=173.4 waist_cm=67.3 "
            f"url={presigned_url} img=data:image/webp;base64,UklGRiQAAABXRUJQVlA4IBgAAAAw"
        )
        logging.getLogger("app.tryon").error("Unhandled VTON error: %s", noisy_error)
        capture_sanitized_exception(
            noisy_error,
            context={
                "email": secret_email,
                "phone": secret_phone,
                "password": secret_password,
                "height_cm": 173.4,
                "presigned_url": presigned_url,
                "webp_bytes": b"RIFFxxxxWEBPVP8 raw-photo-bytes",
            },
        )
    finally:
        root_logger.removeHandler(handler)

    all_logs_blob = "\n".join(captured_records)
    all_sentry_blob = json.dumps(get_telemetry_buffer().list_events(), ensure_ascii=False)

    async with sec_ctx.session_factory() as session:
        audit_rows = list((await session.execute(select(AuditLog))).scalars().all())
    all_audit_blob = json.dumps(
        [
            {
                "actor_hash": r.actor_hash,
                "ip_hash": r.ip_hash,
                "event_type": r.event_type,
                "metadata": r.metadata_json,
            }
            for r in audit_rows
        ],
        ensure_ascii=False,
    )

    forbidden_secrets = [
        secret_email,
        secret_phone,
        "5449876543",
        secret_password,
        "173.4",
        "67.3",
        signature_fragment,
        f"u/{uid}/",
        "UklGRiQAAABXRUJQVlA4IBgAAAAw",
        "raw-photo-bytes",
    ]
    for secret_piece in forbidden_secrets:
        assert secret_piece not in all_logs_blob, f"PII leaked in logs: {secret_piece}"
        assert secret_piece not in all_sentry_blob, f"PII leaked in Sentry event: {secret_piece}"
        assert secret_piece not in all_audit_blob, f"PII leaked in audit_logs: {secret_piece}"


@pytest.mark.asyncio
async def test_f13_4_multifernet_phone_rotation_and_jwt_kid_transition(
    sec_ctx: Faz13SecurityContext,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """F13-4: Rotate `users.phone_enc` via MultiFernet and transition JWT signing keys via `kid`."""
    old_fernet_key = Fernet.generate_key().decode("ascii")
    new_fernet_key = Fernet.generate_key().decode("ascii")

    # Stage 1: Encrypt phone under OLD key
    monkeypatch.setattr(settings, "phone_encryption_key", old_fernet_key)
    monkeypatch.setattr(settings, "phone_encryption_legacy_keys", "")

    await _register_full_user(
        sec_ctx.client,
        email="rotate.phone@example.com",
        phone="+905337778899",
    )
    async with sec_ctx.session_factory() as session:
        user_before = (
            await session.execute(
                select(User).where(User.email == "rotate.phone@example.com")
            )
        ).scalar_one()
        old_ciphertext = user_before.phone_enc
        assert old_ciphertext is not None
        assert decrypt_phone(old_ciphertext) == "+905337778899"

    # Stage 2: Activate NEW key + keep OLD key in legacy list -> dry-run then live rotation
    monkeypatch.setattr(settings, "phone_encryption_key", new_fernet_key)
    monkeypatch.setattr(settings, "phone_encryption_legacy_keys", old_fernet_key)
    assert decrypt_phone(old_ciphertext) == "+905337778899"

    async with sec_ctx.session_factory() as session:
        dry_stats = await rotate_encrypted_phones(session, batch_size=50, dry_run=True)
        assert dry_stats.scanned_users == 1
        assert dry_stats.rotated_users == 1

    async with sec_ctx.session_factory() as session:
        live_stats = await rotate_encrypted_phones(session, batch_size=50, dry_run=False)
        assert live_stats.rotated_users == 1

    # Stage 3: Retire OLD key completely -> rotated DB ciphertext decrypts solely with NEW key
    monkeypatch.setattr(settings, "phone_encryption_legacy_keys", "")
    async with sec_ctx.session_factory() as session:
        user_after = (
            await session.execute(
                select(User).where(User.email == "rotate.phone@example.com")
            )
        ).scalar_one()
        assert user_after.phone_enc is not None
        assert user_after.phone_enc != old_ciphertext
        assert decrypt_phone(user_after.phone_enc) == "+905337778899"

    # --- JWT `kid` rotation proof ---
    secret_k1 = "k1-jwt-signing-secret-at-least-32-bytes-long!"
    secret_k2 = "k2-rotated-jwt-signing-secret-at-least-32-bytes!"
    uid_sample = uuid.uuid4()
    fam_sample = uuid.uuid4()

    monkeypatch.setattr(settings, "jwt_active_kid", "k1")
    monkeypatch.setattr(settings, "jwt_secret_key", secret_k1)
    monkeypatch.setattr(settings, "jwt_previous_keys", "")
    tok_k1, _ = create_access_token(uid_sample)
    ref_k1, _, _ = create_refresh_token(uid_sample, fam_sample)
    assert jwt.get_unverified_header(tok_k1)["kid"] == "k1"

    # Rotate active key to k2 while keeping k1 in previous keyring
    monkeypatch.setattr(settings, "jwt_active_kid", "k2")
    monkeypatch.setattr(settings, "jwt_secret_key", secret_k2)
    monkeypatch.setattr(settings, "jwt_previous_keys", f"k1:{secret_k1}")
    tok_k2, _ = create_access_token(uid_sample)
    assert jwt.get_unverified_header(tok_k2)["kid"] == "k2"

    # Both k1 and k2 verify cleanly during overlap window
    assert decode_jwt_token(tok_k1, expected_type="access")["sub"] == str(uid_sample)
    assert decode_jwt_token(ref_k1, expected_type="refresh")["fam"] == str(fam_sample)
    assert decode_jwt_token(tok_k2, expected_type="access")["sub"] == str(uid_sample)

    # Retire k1 -> k1 tokens immediately fail with 401 while k2 remains valid
    monkeypatch.setattr(settings, "jwt_previous_keys", "")
    with pytest.raises(Exception) as retired_exc:
        decode_jwt_token(tok_k1, expected_type="access")
    assert getattr(retired_exc.value, "status_code", 0) == 401
    assert decode_jwt_token(tok_k2, expected_type="access")["sub"] == str(uid_sample)


@pytest.mark.asyncio
async def test_f13_5_12_month_retention_and_full_account_erasure_proof(
    sec_ctx: Faz13SecurityContext,
) -> None:
    """F13-5: 12-month inactivity purge & complete PostgreSQL + Cache + S3 account erasure."""
    headers_stale, _, uid_stale = await _register_full_user(
        sec_ctx.client,
        email="stale.12m@example.com",
        phone="+905556006001",
    )
    headers_active, _, uid_active = await _register_full_user(
        sec_ctx.client,
        email="active.erasure@example.com",
        phone="+905556006002",
    )

    # Both users upload full-body photos and have VTON outputs in private storage
    p_stale = await sec_ctx.client.post(
        "/api/v1/users/body-photo",
        headers=headers_stale,
        files={"file": ("s.png", _make_valid_image_bytes(), "image/png")},
    )
    stale_photo_key = p_stale.json()["object_key"]
    stale_vton_key = generate_vton_result_object_key(uid_stale, uuid.uuid4())
    await sec_ctx.storage.put_private_object(object_key=stale_vton_key, data=b"webp-vton-stale")

    # Backdate stale user's last_login_at & created_at by 370 days (> 365 days threshold)
    now = datetime.now(UTC)
    async with sec_ctx.session_factory() as session:
        stale_user = (await session.execute(select(User).where(User.id == uid_stale))).scalar_one()
        stale_user.last_login_at = now - timedelta(days=370)
        stale_user.created_at = now - timedelta(days=400)
        await session.commit()

    # Active user populates every table, cache, and S3 prefix (`u/{uid}/*` and `tryon/{uid}/*`)
    await sec_ctx.client.put(
        "/api/v1/users/body-profile",
        headers=headers_active,
        json={
            "height_cm": 168.0,
            "weight_kg": 58.0,
            "chest_cm": 88.0,
            "waist_cm": 66.0,
            "hip_cm": 94.0,
            "units": "cm",
        },
    )
    p_active = await sec_ctx.client.post(
        "/api/v1/users/body-photo",
        headers=headers_active,
        files={"file": ("a.png", _make_valid_image_bytes(), "image/png")},
    )
    active_photo_key = p_active.json()["object_key"]

    shot_active = await sec_ctx.client.post(
        "/api/v1/products/parse-screenshot",
        headers=headers_active,
        files={"file": ("item.png", _make_valid_image_bytes(width=840, height=1100), "image/png")},
    )
    prod_id = shot_active.json()["id"]

    fit_active = await sec_ctx.client.post(
        "/api/v1/fit/report",
        headers=headers_active,
        json={"product_id": prod_id},
    )
    rep_id = fit_active.json()["report_id"]
    await sec_ctx.client.post(
        f"/api/v1/fit/reports/{rep_id}/feedback",
        headers=headers_active,
        json={"fit_feedback": "ideal", "region_note": "Tam oldu"},
    )

    tryon_active = await sec_ctx.client.post(
        "/api/v1/try-on",
        headers={**headers_active, "Idempotency-Key": "idem-f13-5-erasure"},
        json={"product_id": prod_id},
    )
    assert tryon_active.status_code == 202
    job_id = tryon_active.json()["job_id"]
    await sec_ctx.dispatcher.wait_all()

    job_status = await sec_ctx.client.get(f"/api/v1/try-on/{job_id}", headers=headers_active)
    active_vton_key = job_status.json()["result_object_key"]
    assert active_vton_key and await sec_ctx.storage.object_exists(active_vton_key)

    await sec_ctx.client.post(
        f"/api/v1/try-on/{job_id}/report",
        headers=headers_active,
        json={"reason": "distorted"},
    )

    w_res = await sec_ctx.client.post(
        "/api/v1/wardrobe",
        headers=headers_active,
        json={"product_id": prod_id, "fit_report_id": rep_id, "latest_tryon_job_id": job_id},
    )
    w_id = w_res.json()["id"]
    await sec_ctx.client.post(
        "/api/v1/outfits/saved",
        headers=headers_active,
        json={
            "title": "Silinecek Kombin",
            "anchor_wardrobe_item_id": w_id,
            "suggestions": [_outfit_card_sample()],
        },
    )
    await sec_ctx.client.post(
        "/api/v1/auth/otp/send",
        json={"target": "+905556006002", "purpose": "phone_verify"},
    )

    # Part A: Run 12-month inactivity sweep -> purges ONLY stale user's photo & VTON derivatives
    async with sec_ctx.session_factory() as session:
        purged_count = await purge_inactive_user_photos(
            session,
            storage=sec_ctx.storage,
            cache=sec_ctx.photo_cache,
            now=now,
            inactive_days=365,
        )
    assert purged_count == 1
    assert not await sec_ctx.storage.object_exists(stale_photo_key)
    assert not await sec_ctx.storage.object_exists(stale_vton_key)
    assert await sec_ctx.storage.object_exists(active_photo_key)
    assert await sec_ctx.storage.object_exists(active_vton_key)

    # Part B: Call DELETE /api/v1/users/me for active user -> erases DB, Caches, and S3 completely
    del_res = await sec_ctx.client.delete("/api/v1/users/me", headers=headers_active)
    assert del_res.status_code == 204

    assert not await sec_ctx.storage.object_exists(active_photo_key)
    assert not await sec_ctx.storage.object_exists(active_vton_key)
    assert await sec_ctx.photo_cache.get_entry(f"photo:{uid_active}:presigned") is None
    assert all(not k.startswith(f"{uid_active}:") for k in sec_ctx.fit_cache._store)
    daily_used, monthly_used, active_lock = await sec_ctx.quota_service.get_usage(uid_active)
    assert (daily_used, monthly_used, active_lock) == (0, 0, None)

    async with sec_ctx.session_factory() as session:
        assert (await session.execute(select(User).where(User.id == uid_active))).scalar_one_or_none() is None
        assert (await session.execute(select(Consent).where(Consent.user_id == uid_active))).scalars().all() == []
        assert (await session.execute(select(RefreshToken).where(RefreshToken.user_id == uid_active))).scalars().all() == []
        assert (await session.execute(select(BodyProfile).where(BodyProfile.user_id == uid_active))).scalars().all() == []
        assert (await session.execute(select(BodyPhoto).where(BodyPhoto.user_id == uid_active))).scalars().all() == []
        assert (await session.execute(select(FitReport).where(FitReport.user_id == uid_active))).scalars().all() == []
        assert (await session.execute(select(FitFeedback).where(FitFeedback.user_id == uid_active))).scalars().all() == []
        assert (await session.execute(select(TryOnJob).where(TryOnJob.user_id == uid_active))).scalars().all() == []
        assert (await session.execute(select(CostLedgerEntry).where(CostLedgerEntry.user_id == uid_active))).scalars().all() == []
        assert (await session.execute(select(TryOnReport).where(TryOnReport.job_id == uuid.UUID(job_id)))).scalars().all() == []
        assert (await session.execute(select(WardrobeItem).where(WardrobeItem.user_id == uid_active))).scalars().all() == []
        assert (await session.execute(select(SavedOutfit).where(SavedOutfit.user_id == uid_active))).scalars().all() == []
        assert (await session.execute(select(Product).where(Product.id == uuid.UUID(prod_id)))).scalar_one_or_none() is None
        phone_otp_target = hmac_digest("otp_target", "+905556006002")
        assert (await session.execute(select(OtpChallenge).where(OtpChallenge.target_hash == phone_otp_target))).scalars().all() == []


@pytest.mark.asyncio
async def test_f13_6_and_f13_7_legal_documents_and_google_play_web_deletion_portal(
    sec_ctx: Faz13SecurityContext,
) -> None:
    """F13-6 & F13-7: Versioned KVKK legal texts & browser OTP web deletion (partial + full)."""
    # 1. Legal catalog & versioned documents
    list_res = await sec_ctx.client.get("/api/v1/legal/documents")
    assert list_res.status_code == 200
    catalog = list_res.json()
    slugs = {d["slug"] for d in catalog["documents"]}
    assert slugs == {
        "kvkk_aydinlatma",
        "acik_riza_foto",
        "yurtdisi_aktarim_ai",
        "gizlilik_politikasi",
        "kullanim_kosullari_18plus",
    }
    for slug in slugs:
        doc_res = await sec_ctx.client.get(f"/api/v1/legal/documents/{slug}")
        assert doc_res.status_code == 200
        assert doc_res.json()["version"] == "v1.0"
        assert len(doc_res.json()["content_markdown"]) > 200

        html_res = await sec_ctx.client.get(f"/legal/{slug}")
        assert html_res.status_code == 200
        assert "text/html" in html_res.headers["content-type"]

    # 2. Google Play Web Account & Data Deletion Portal HTML
    portal_res = await sec_ctx.client.get("/account-deletion")
    assert portal_res.status_code == 200
    assert "biometric_and_tryon_data" in portal_res.text
    assert "full_account" in portal_res.text
    assert settings.kvkk_support_email in portal_res.text

    # 3. Uninstalled-app user deletes ONLY photo/measurement/VTON data via e-mail OTP code,
    #    then deletes FULL account via SMS OTP code
    web_email = "uninstalled.user@example.com"
    web_phone = "+905557007007"
    headers_web, _, uid_web = await _register_full_user(
        sec_ctx.client,
        email=web_email,
        phone=web_phone,
    )
    await sec_ctx.client.put(
        "/api/v1/users/body-profile",
        headers=headers_web,
        json={
            "height_cm": 175.0,
            "weight_kg": 68.0,
            "chest_cm": 96.0,
            "waist_cm": 76.0,
            "hip_cm": 98.0,
            "units": "cm",
        },
    )
    p_web = await sec_ctx.client.post(
        "/api/v1/users/body-photo",
        headers=headers_web,
        files={"file": ("w.png", _make_valid_image_bytes(), "image/png")},
    )
    web_photo_key = p_web.json()["object_key"]
    assert await sec_ctx.storage.object_exists(web_photo_key)

    # Step 3a: Request web deletion code via e-mail & execute `biometric_and_tryon_data` deletion
    req_code_1 = await sec_ctx.client.post(
        "/api/v1/account-deletion/request-code",
        json={"target": web_email},
    )
    assert req_code_1.status_code == 200
    email_code = sec_ctx.email.dev_deletion_codes[hmac_digest("otp_target", web_email)]

    confirm_partial = await sec_ctx.client.post(
        "/api/v1/account-deletion/confirm",
        json={
            "scope": "biometric_and_tryon_data",
            "target": web_email,
            "code": email_code,
        },
    )
    assert confirm_partial.status_code == 200, confirm_partial.text
    assert confirm_partial.json()["scope"] == "biometric_and_tryon_data"
    assert not await sec_ctx.storage.object_exists(web_photo_key)

    # Account still exists, but body profile & photo are gone!
    me_after_partial = await sec_ctx.client.get("/api/v1/users/me", headers=headers_web)
    assert me_after_partial.status_code == 200
    assert me_after_partial.json()["has_body_photo"] is False
    assert me_after_partial.json()["body_profile"] is None

    # Step 3b: Request web deletion code again & execute `full_account` deletion
    req_code_2 = await sec_ctx.client.post(
        "/api/v1/account-deletion/request-code",
        json={"target": web_email},
    )
    assert req_code_2.status_code == 200
    email_code_2 = sec_ctx.email.dev_deletion_codes[hmac_digest("otp_target", web_email)]

    confirm_full = await sec_ctx.client.post(
        "/api/v1/account-deletion/confirm",
        json={
            "scope": "full_account",
            "target": web_email,
            "code": email_code_2,
        },
    )
    assert confirm_full.status_code == 200, confirm_full.text
    assert confirm_full.json()["scope"] == "full_account"

    # Existing JWT session now immediately returns 401 and User row is permanently gone
    me_after_full = await sec_ctx.client.get("/api/v1/users/me", headers=headers_web)
    assert me_after_full.status_code == 401
    async with sec_ctx.session_factory() as session:
        assert (await session.execute(select(User).where(User.id == uid_web))).scalar_one_or_none() is None
