"""Faz 11 tests: DB indexes/EXPLAIN, pooling, circuit breaker, zombie reaper, health, telemetry."""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.ai_engine.client import OpenAICompatibleProductExtractor
from app.ai_engine.fit_explainer import FitExplanationService
from app.ai_engine.outfit_query_generator import OutfitQueryService
from app.core.circuit_breaker import (
    AsyncCircuitBreaker,
    CircuitBreakerOpenError,
    get_circuit_breaker,
    reset_all_circuit_breakers,
)
from app.core.config import settings
from app.core.http_client import close_http_client, get_http_client
from app.db.base import Base
from app.db.session import get_db_session
from app.main import app
from app.models.auth import Consent, User
from app.models.body import BodyPhoto
from app.models.product import Product
from app.models.tryon import CostLedgerEntry, TryOnDeadLetter, TryOnJob
from app.schemas.product import ParsedProductPayload
from app.services.cost_telemetry import get_cost_telemetry_service
from app.services.fit.fit_engine import evaluate_fit
from app.services.outfits.color_harmony import build_color_harmony_plan
from app.services.outfits.outfit_rules import select_complementary_slots
from app.services.storage import get_object_storage
from app.services.tryon.reaper import reap_zombie_tryon_jobs
from app.services.tryon_quota import InMemoryTryOnQuotaService, get_tryon_quota_service


@pytest.fixture
async def db_session_maker():
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    async def _override():
        async with maker() as session:
            yield session

    app.dependency_overrides[get_db_session] = _override
    yield maker
    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.fixture(autouse=True)
async def _reset_singletons():
    await reset_all_circuit_breakers()
    await get_cost_telemetry_service().reset()
    yield
    await reset_all_circuit_breakers()
    await get_cost_telemetry_service().reset()


async def test_f11_2_indexes_and_explain_query_plans(db_session_maker) -> None:
    """Verify Faz 11 composite indexes exist and 5 hot queries use index plans (no full scan)."""
    uid = str(uuid.uuid4())
    async with db_session_maker() as session:
        # Check created indexes in SQLite sqlite_master
        idx_rows = (
            await session.execute(
                text("SELECT name FROM sqlite_master WHERE type='index'")
            )
        ).scalars().all()
        expected = {
            "ix_fit_reports_user_created",
            "ix_wardrobe_items_user_favorite",
            "ix_wardrobe_items_user_created",
            "ix_tryon_jobs_status_created",
            "ix_tryon_jobs_status_updated",
            "ix_tryon_jobs_user_created",
        }
        assert expected.issubset(set(idx_rows))

        queries = [
            (
                "fit_reports_by_user_created",
                "EXPLAIN QUERY PLAN SELECT id FROM fit_reports "
                f"WHERE user_id = '{uid}' ORDER BY created_at DESC LIMIT 10",
            ),
            (
                "wardrobe_by_user_favorite",
                "EXPLAIN QUERY PLAN SELECT id FROM wardrobe_items "
                f"WHERE user_id = '{uid}' AND is_favorite = 1",
            ),
            (
                "wardrobe_by_user_created",
                "EXPLAIN QUERY PLAN SELECT id FROM wardrobe_items "
                f"WHERE user_id = '{uid}' ORDER BY created_at DESC LIMIT 20",
            ),
            (
                "tryon_jobs_by_status_created",
                "EXPLAIN QUERY PLAN SELECT id FROM tryon_jobs "
                "WHERE status = 'fitting' AND created_at < '2026-01-01T00:00:00Z'",
            ),
            (
                "products_by_hash",
                "EXPLAIN QUERY PLAN SELECT id FROM products WHERE product_hash = 'abc123'",
            ),
        ]
        for label, sql in queries:
            rows = (await session.execute(text(sql))).fetchall()
            plan_text = " ".join(str(r[-1]) for r in rows).upper()
            assert "SEARCH" in plan_text or "USING INDEX" in plan_text, (
                f"Query '{label}' did not use an index: {plan_text}"
            )


async def test_f11_3_shared_http_client_singleton_lifecycle() -> None:
    """Verify singleton httpx.AsyncClient reuse and graceful close."""
    c1 = get_http_client()
    c2 = get_http_client()
    assert c1 is c2
    assert not c1.is_closed
    await close_http_client()
    assert c1.is_closed
    c3 = get_http_client()
    assert c3 is not c1
    await close_http_client()


async def test_f11_4_circuit_breaker_state_transitions_and_fallbacks() -> None:
    """Verify closed -> open -> half_open -> closed and deterministic LLM fallbacks."""
    breaker = AsyncCircuitBreaker(
        "test_provider",
        failure_threshold=2,
        recovery_timeout_seconds=0.1,
        half_open_max_calls=1,
    )
    assert breaker.state == "closed"
    await breaker.record_failure()
    assert breaker.state == "closed"
    await breaker.record_failure()
    assert breaker.state == "open"

    with pytest.raises(CircuitBreakerOpenError):
        await breaker.before_call()

    await asyncio.sleep(0.12)
    await breaker.before_call()
    assert breaker.state == "half_open"
    await breaker.record_success()
    assert breaker.state == "closed"

    # FitExplanationService falls back immediately when fit_llm circuit is open
    fit_breaker = get_circuit_breaker("fit_llm")
    for _ in range(settings.circuit_breaker_failure_threshold):
        await fit_breaker.record_failure()
    assert fit_breaker.state == "open"

    class _BoomFitClient:
        async def synthesize(self, _payload):
            raise AssertionError("Should not be called while circuit is open")

    fit_result = evaluate_fit(
        {
            "height_cm": 170.0,
            "weight_kg": 62.0,
            "chest_cm": 90.0,
            "waist_cm": 72.0,
            "hip_cm": 96.0,
        },
        ParsedProductPayload(
            title="Test Gömlek", category="ust", source="link_llm", confidence=0.9
        ),
        body_shape_type="hourglass",
    )
    explanation, source, _ = await FitExplanationService(llm_client=_BoomFitClient()).generate(
        fit_result
    )
    assert source == "fallback"
    assert explanation.size_advice

    # OutfitQueryService falls back immediately when outfit_llm circuit is open
    outfit_breaker = get_circuit_breaker("outfit_llm")
    for _ in range(settings.circuit_breaker_failure_threshold):
        await outfit_breaker.record_failure()

    class _BoomOutfitClient:
        async def generate_queries(self, _payload):
            raise AssertionError("Should not be called while circuit is open")

    slot_rules = select_complementary_slots("upper", occasion="casual", season="mevsimlik")
    harmony_plan = build_color_harmony_plan(
        dominant_color="lacivert",
        title="Lacivert Gömlek",
        slots=[r.slot for r in slot_rules],
        occasion="casual",
    )
    queries, o_source = await OutfitQueryService(llm_client=_BoomOutfitClient()).generate(
        anchor_summary={"kategori": "upper"},
        slot_rules=slot_rules,
        color_recs=harmony_plan.slot_recommendations,
        occasion="casual",
        season="mevsimlik",
    )
    assert o_source == "fallback"
    assert len(queries) == 3

    # Vision LLM raises 503 AI_PROVIDER_TEMPORARILY_UNAVAILABLE when circuit is open
    vision_breaker = get_circuit_breaker("vision_llm")
    for _ in range(settings.circuit_breaker_failure_threshold):
        await vision_breaker.record_failure()
    extractor = OpenAICompatibleProductExtractor(api_key="test-key", model="gpt-4o-mini")
    with pytest.raises(Exception) as exc_info:
        await extractor.extract_from_text("deneme ürün", "https://trendyol.com/p/1")
    assert getattr(exc_info.value, "code", None) == "AI_PROVIDER_TEMPORARILY_UNAVAILABLE"
    assert getattr(exc_info.value, "status_code", None) == 503


async def test_f11_4_vton_circuit_open_does_not_deduct_quota(db_session_maker) -> None:
    """When VTON circuit breaker is open, POST /try-on returns 503 and burns 0 quota."""
    quota = InMemoryTryOnQuotaService()
    app.dependency_overrides[get_tryon_quota_service] = lambda: quota

    async with db_session_maker() as session:
        user = User(
            first_name="Test",
            last_name="User",
            email="cb-vton@example.com",
            password_hash="x",
            is_adult_confirmed=True,
        )
        session.add(user)
        await session.flush()
        for ctype in ("aydinlatma_okundu", "acik_riza_foto", "yurtdisi_aktarim_ai"):
            session.add(Consent(user_id=user.id, type=ctype, version="1.0"))
        photo = BodyPhoto(
            user_id=user.id,
            object_key=f"u/{user.id}/body.webp",
            sha256="a" * 64,
            width=640,
            height=960,
            size_bytes=1024,
        )
        session.add(photo)
        await get_object_storage().put_private_object(
            object_key=photo.object_key,
            data=b"fake-webp",
        )
        product = Product(
            product_hash="prodhash1234",
            title="Test Tişört",
            category="ust",
            image_url="https://cdn.dsmcdn.com/test.jpg",
            source="link_llm",
            confidence=0.9,
        )
        session.add(product)
        await session.commit()
        uid, pid = user.id, product.id

    # Trip VTON circuit breaker
    vton_breaker = get_circuit_breaker("vton")
    for _ in range(settings.circuit_breaker_failure_threshold):
        await vton_breaker.record_failure()

    from app.core.security import create_access_token

    token, _ = create_access_token(uid)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/try-on",
            headers={"Authorization": f"Bearer {token}", "Idempotency-Key": "cb-test-key-1"},
            json={"product_id": str(pid)},
        )
    assert resp.status_code == 503
    assert resp.json()["error"]["code"] == "AI_PROVIDER_TEMPORARILY_UNAVAILABLE"

    # Verify zero quota consumed
    daily_used, monthly_used, _ = await quota.get_usage(uid)
    assert daily_used == 0
    assert monthly_used == 0


async def test_f11_5_zombie_reaper_refunds_quota_and_writes_dlq(db_session_maker) -> None:
    """Zombie jobs stuck >120s transition to failed, refund quota, and insert DLQ record."""
    quota = InMemoryTryOnQuotaService()
    uid = uuid.uuid4()
    jid = uuid.uuid4()
    res = await quota.reserve(
        user_id=uid,
        reservation_id=str(jid),
        daily_limit=5,
        monthly_limit=30,
    )
    stale_time = datetime.now(UTC) - timedelta(seconds=180)

    async with db_session_maker() as session:
        user = User(
            id=uid,
            first_name="Zombie",
            last_name="User",
            email="zombie@example.com",
            password_hash="x",
            is_adult_confirmed=True,
        )
        session.add(user)
        await session.flush()
        photo = BodyPhoto(
            user_id=uid,
            object_key=f"u/{uid}/z.webp",
            sha256="b" * 64,
            width=640,
            height=960,
            size_bytes=1024,
        )
        session.add(photo)
        await session.flush()
        job = TryOnJob(
            id=jid,
            user_id=uid,
            body_photo_id=photo.id,
            body_photo_hash="b" * 64,
            product_hash="zprod123",
            garment_category="upper_body",
            idempotency_key=res.reservation_id,
            status="fitting",
            stage="fitting",
            provider_name="fake",
            quota_settled=False,
            created_at=stale_time,
            updated_at=stale_time,
        )
        session.add(job)
        await session.commit()
        jid = job.id

    reaped = await reap_zombie_tryon_jobs(
        session_maker=db_session_maker,
        quota_service=quota,
        stale_seconds=120,
    )
    assert reaped == 1

    daily_used, _, active_job = await quota.get_usage(uid)
    assert daily_used == 0
    assert active_job is None

    async with db_session_maker() as session:
        from sqlalchemy import select

        updated_job = (
            await session.execute(select(TryOnJob).where(TryOnJob.id == jid))
        ).scalar_one()
        assert updated_job.status == "failed"
        assert updated_job.error_code == "ZOMBIE_JOB_REAPED"
        assert updated_job.quota_settled is True

        dlq = (
            await session.execute(select(TryOnDeadLetter).where(TryOnDeadLetter.job_id == jid))
        ).scalar_one_or_none()
        assert dlq is not None
        assert dlq.error_code == "ZOMBIE_JOB_REAPED"

        refund_entry = (
            await session.execute(
                select(CostLedgerEntry).where(
                    CostLedgerEntry.job_id == jid,
                    CostLedgerEntry.entry_type == "refund",
                )
            )
        ).scalar_one_or_none()
        assert refund_entry is not None


async def test_f11_6_deep_health_live_and_ready(db_session_maker, monkeypatch) -> None:
    """Verify /health/live (200) and /health/ready (200 healthy, 503 degraded)."""
    monkeypatch.setattr(settings, "app_env", "test")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        live_r = await client.get("/health/live")
        assert live_r.status_code == 200
        assert live_r.json()["status"] == "ok"

        ready_r = await client.get("/health/ready")
        assert ready_r.status_code == 200
        body = ready_r.json()
        assert body["status"] == "ready"
        assert body["checks"]["database"] == "ok"
        assert "storage" in body["checks"]

        # Simulate storage outage -> 503 not_ready
        class _BrokenStorage:
            async def check_health(self) -> bool:
                return False

        app.dependency_overrides[get_object_storage] = lambda: _BrokenStorage()
        degraded_r = await client.get("/health/ready")
        assert degraded_r.status_code == 503
        assert degraded_r.json()["status"] == "not_ready"
        assert degraded_r.json()["checks"]["storage"] == "error"


async def test_f11_7_and_f11_8_cost_telemetry_and_budget_kill_switch(
    db_session_maker, monkeypatch
) -> None:
    """Verify cost telemetry, 80% budget alert, and 100% VTON kill-switch without quota loss."""
    monkeypatch.setattr(settings, "daily_ai_budget_usd", 1.0)
    monkeypatch.setattr(settings, "monthly_ai_budget_usd", 100.0)

    alerts: list[tuple[str, float, float, float]] = []

    class _SpyNotifier:
        async def send_threshold_alert(self, *, period, ratio, spent_usd, limit_usd):
            alerts.append((period, ratio, spent_usd, limit_usd))

    telemetry = get_cost_telemetry_service()
    telemetry.set_notifier(_SpyNotifier())

    # Record cache hit + miss
    await telemetry.record_usage(
        provider="fit_llm",
        operation="fit_report_cache",
        cache_hit=True,
        explicit_cost_usd=0.0,
    )
    # 0.85 USD -> crosses 80% threshold
    await telemetry.record_usage(
        provider="fal_fashn_v1_5",
        operation="vton_generate",
        duration_ms=1200.0,
        cache_hit=False,
        vton_credits=1,
        explicit_cost_usd=0.85,
    )
    assert len(alerts) == 1
    assert alerts[0][0] == "daily"
    assert alerts[0][1] >= 0.80

    kill_active, _ = await telemetry.is_vton_kill_switch_active()
    assert kill_active is False

    # Push past 1.00 USD -> activates kill-switch
    await telemetry.record_usage(
        provider="fal_fashn_v1_5",
        operation="vton_generate",
        duration_ms=1000.0,
        cache_hit=False,
        vton_credits=1,
        explicit_cost_usd=0.20,
    )
    kill_active, period = await telemetry.is_vton_kill_switch_active()
    assert kill_active is True
    assert period == "daily"

    # Verify /api/v1/metrics/ai-cost endpoint
    async with db_session_maker() as session:
        user = User(
            first_name="Metrics",
            last_name="User",
            email="metrics@example.com",
            password_hash="x",
            is_adult_confirmed=True,
        )
        session.add(user)
        await session.flush()
        for ctype in ("aydinlatma_okundu", "acik_riza_foto", "yurtdisi_aktarim_ai"):
            session.add(Consent(user_id=user.id, type=ctype, version="1.0"))
        photo = BodyPhoto(
            user_id=user.id,
            object_key=f"u/{user.id}/m.webp",
            sha256="c" * 64,
            width=640,
            height=960,
            size_bytes=1024,
        )
        session.add(photo)
        await get_object_storage().put_private_object(
            object_key=photo.object_key,
            data=b"fake-webp",
        )
        product = Product(
            product_hash="mprod123",
            title="Test Elbise",
            category="elbise",
            image_url="https://cdn.dsmcdn.com/m.jpg",
            source="link_llm",
            confidence=0.9,
        )
        session.add(product)
        await session.commit()
        uid, pid = user.id, product.id

    from app.core.security import create_access_token

    token, _ = create_access_token(uid)
    quota = InMemoryTryOnQuotaService()
    app.dependency_overrides[get_tryon_quota_service] = lambda: quota

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        m_resp = await client.get(
            "/api/v1/metrics/ai-cost",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert m_resp.status_code == 200
        m_data = m_resp.json()
        assert m_data["kill_switch_active"] is True
        assert m_data["daily_spend_usd"] >= 1.05

        # Paid VTON blocked with 503 AI_BUDGET_LIMIT_REACHED and 0 quota deducted
        t_resp = await client.post(
            "/api/v1/try-on",
            headers={"Authorization": f"Bearer {token}", "Idempotency-Key": "budget-kill-1"},
            json={"product_id": str(pid)},
        )
        assert t_resp.status_code == 503
        assert t_resp.json()["error"]["code"] == "AI_BUDGET_LIMIT_REACHED"

    daily_used, _, _ = await quota.get_usage(uid)
    assert daily_used == 0
