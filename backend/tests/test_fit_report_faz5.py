from collections.abc import AsyncGenerator
from typing import Any

import httpx
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.ai_engine.fit_explainer import (
    FitExplanationClient,
    FitExplanationService,
    get_fit_explanation_service,
)
from app.db.base import Base
from app.db.session import get_db_session
from app.main import create_app
from app.models.product import Product
from app.schemas.fit import FitExplanation
from app.services.fit.report_cache import InMemoryFitReportCache, get_fit_report_cache
from app.services.fit.tone_guard import find_tone_violations
from app.services.notifications import ConsoleSmsProvider, get_sms_provider
from app.services.rate_limit import InMemoryRateLimiter, get_rate_limiter


class SpyFitLLMClient(FitExplanationClient):
    def __init__(
        self,
        *,
        mode: str = "ok",
    ) -> None:
        self.calls = 0
        self.last_payload: dict[str, Any] | None = None
        self.mode = mode

    async def synthesize(self, summary_payload: dict[str, Any]) -> FitExplanation:
        self.calls += 1
        self.last_payload = summary_payload
        if self.mode == "timeout":
            raise httpx.TimeoutException("Timed out after 4s")
        if self.mode == "banned":
            return FitExplanation(
                why_it_fits=["Kilo verip daha ince görünmek için ideal bir kesim."],
                watch_outs=[],
                size_advice="M bedeni tercih edebilirsiniz.",
            )
        return FitExplanation(
            why_it_fits=["Omuz ve göğüs hattında dengeli bir kalıp sunuyor."],
            watch_outs=["Keten dokusu yıkamada hafif çekme gösterebilir."],
            size_advice="En dengeli oturuş için M bedenini öneriyoruz.",
        )


class Faz5TestContext:
    def __init__(
        self,
        client: AsyncClient,
        llm: SpyFitLLMClient,
        cache: InMemoryFitReportCache,
        session_maker: async_sessionmaker[AsyncSession],
    ) -> None:
        self.client = client
        self.llm = llm
        self.cache = cache
        self.session_maker = session_maker


@pytest.fixture
async def ctx() -> AsyncGenerator[Faz5TestContext, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    spy_llm = SpyFitLLMClient(mode="ok")
    cache = InMemoryFitReportCache()
    limiter = InMemoryRateLimiter()
    sms_provider = ConsoleSmsProvider()

    app = create_app()

    async def override_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_maker() as session:
            yield session

    app.dependency_overrides[get_db_session] = override_db
    app.dependency_overrides[get_fit_report_cache] = lambda: cache
    app.dependency_overrides[get_fit_explanation_service] = lambda: FitExplanationService(
        llm_client=spy_llm
    )
    app.dependency_overrides[get_rate_limiter] = lambda: limiter
    app.dependency_overrides[get_sms_provider] = lambda: sms_provider

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield Faz5TestContext(
            client=client,
            llm=spy_llm,
            cache=cache,
            session_maker=session_maker,
        )

    await engine.dispose()


async def _register_user(
    client: AsyncClient,
    email: str = "fit@example.com",
    phone: str = "+905551112244",
) -> str:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Deniz",
            "last_name": "Yılmaz",
            "email": email,
            "phone": phone,
            "password": "StrongPassword123!",
            "birth_year": 1995,
            "is_adult_confirmed": True,
            "device_id": "pixel-8-pro",
            "consents": [
                {"type": "kvkk_aydinlatma", "version": "v1.0", "granted": True},
                {"type": "acik_riza_foto", "version": "v1.0", "granted": True},
            ],
        },
    )
    assert resp.status_code == 201, resp.text
    return str(resp.json()["access_token"])


async def _upsert_body_profile(
    client: AsyncClient,
    token: str,
    *,
    chest_cm: float = 92.0,
    waist_cm: float = 74.0,
    hip_cm: float = 98.0,
) -> None:
    resp = await client.put(
        "/api/v1/users/body-profile",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "height_cm": 170.0,
            "weight_kg": 63.0,
            "chest_cm": chest_cm,
            "waist_cm": waist_cm,
            "hip_cm": hip_cm,
            "shoulder_cm": 40.0,
            "inseam_cm": 78.0,
            "units": "cm",
        },
    )
    assert resp.status_code == 200, resp.text


async def _insert_product(ctx: Faz5TestContext) -> str:
    async with ctx.session_maker() as session:
        product = Product(
            product_hash="hash_faz5_shirt_001",
            title="Keten Karışımlı Gömlek",
            brand="StyloTest",
            category="gomlek",
            fabric_json=[{"name": "Keten", "pct": 100.0}],
            fit="regular",
            stretch="none",
            size_chart_json={
                "S": {"chest_cm": 92.0, "waist_cm": 76.0, "hip_cm": 96.0, "length_cm": 68.0},
                "M": {"chest_cm": 98.0, "waist_cm": 82.0, "hip_cm": 102.0, "length_cm": 70.0},
                "L": {"chest_cm": 104.0, "waist_cm": 88.0, "hip_cm": 108.0, "length_cm": 72.0},
            },
            season_tags_json=["ilkbahar", "yaz"],
            source="link_og",
            confidence=0.9,
        )
        session.add(product)
        await session.commit()
        await session.refresh(product)
        return str(product.id)


@pytest.mark.asyncio
async def test_fit_report_cache_hit_and_profile_invalidation(ctx: Faz5TestContext) -> None:
    token = await _register_user(ctx.client)
    await _upsert_body_profile(ctx.client, token)
    product_id = await _insert_product(ctx)

    # First call -> computes & calls LLM once
    first = await ctx.client.post(
        "/api/v1/fit/report",
        headers={"Authorization": f"Bearer {token}"},
        json={"product_id": product_id},
    )
    assert first.status_code == 200, first.text
    body1 = first.json()
    assert body1["cache_hit"] is False
    assert body1["explanation_source"] == "llm"
    assert body1["recommended_size"] in ("S", "M", "L")
    assert 0 <= body1["score"] <= 100
    assert body1["explanation"]["why_it_fits"]
    assert body1["explanation"]["size_advice"]
    assert ctx.llm.calls == 1
    assert ctx.llm.last_payload is not None
    assert "photo" not in ctx.llm.last_payload

    # Second call -> Redis L1 cache hit, 0 extra LLM calls
    second = await ctx.client.post(
        "/api/v1/fit/report",
        headers={"Authorization": f"Bearer {token}"},
        json={"product_id": product_id},
    )
    assert second.status_code == 200
    body2 = second.json()
    assert body2["cache_hit"] is True
    assert body2["report_id"] == body1["report_id"]
    assert ctx.llm.calls == 1

    # Clear L1 cache -> DB L2 hit, still 0 extra LLM calls
    ctx.cache.clear()
    third = await ctx.client.post(
        "/api/v1/fit/report",
        headers={"Authorization": f"Bearer {token}"},
        json={"product_id": product_id},
    )
    assert third.status_code == 200
    assert third.json()["cache_hit"] is True
    assert ctx.llm.calls == 1

    # Update body profile -> profile_version changes -> recomputes
    await _upsert_body_profile(ctx.client, token, chest_cm=102.0, waist_cm=86.0, hip_cm=106.0)
    fourth = await ctx.client.post(
        "/api/v1/fit/report",
        headers={"Authorization": f"Bearer {token}"},
        json={"product_id": product_id},
    )
    assert fourth.status_code == 200
    assert fourth.json()["cache_hit"] is False
    assert ctx.llm.calls == 2


@pytest.mark.asyncio
async def test_fit_report_timeout_falls_back_to_template(ctx: Faz5TestContext) -> None:
    ctx.llm.mode = "timeout"
    token = await _register_user(ctx.client, email="timeout@example.com")
    await _upsert_body_profile(ctx.client, token)
    product_id = await _insert_product(ctx)

    resp = await ctx.client.post(
        "/api/v1/fit/report",
        headers={"Authorization": f"Bearer {token}"},
        json={"product_id": product_id},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["explanation_source"] == "fallback"
    assert len(body["explanation"]["why_it_fits"]) >= 1
    assert body["explanation"]["size_advice"]


@pytest.mark.asyncio
async def test_tone_guard_blocks_banned_phrases_and_triggers_fallback(
    ctx: Faz5TestContext,
) -> None:
    assert find_tone_violations("Bu model göbeğini gizler ve zayıflatır.")
    assert not find_tone_violations("Bu kalıp omuz ve bel hattında dengeli bir duruş sunar.")

    ctx.llm.mode = "banned"
    token = await _register_user(ctx.client, email="tone@example.com")
    await _upsert_body_profile(ctx.client, token)
    product_id = await _insert_product(ctx)

    resp = await ctx.client.post(
        "/api/v1/fit/report",
        headers={"Authorization": f"Bearer {token}"},
        json={"product_id": product_id},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["explanation_source"] == "fallback"
    combined = " ".join(
        body["explanation"]["why_it_fits"]
        + body["explanation"]["watch_outs"]
        + [body["explanation"]["size_advice"]]
    )
    assert not find_tone_violations(combined)


@pytest.mark.asyncio
async def test_fit_report_missing_body_measurements_returns_422(ctx: Faz5TestContext) -> None:
    token = await _register_user(ctx.client, email="nobody@example.com")
    product_id = await _insert_product(ctx)

    resp = await ctx.client.post(
        "/api/v1/fit/report",
        headers={"Authorization": f"Bearer {token}"},
        json={"product_id": product_id},
    )
    assert resp.status_code == 422, resp.text
    err = resp.json()["error"]
    assert err["code"] == "MISSING_BODY_MEASUREMENTS"
    assert err["missing_fields"]


@pytest.mark.asyncio
async def test_get_fit_report_and_submit_feedback(ctx: Faz5TestContext) -> None:
    token = await _register_user(ctx.client, email="fb@example.com")
    await _upsert_body_profile(ctx.client, token)
    product_id = await _insert_product(ctx)

    create_resp = await ctx.client.post(
        "/api/v1/fit/report",
        headers={"Authorization": f"Bearer {token}"},
        json={"product_id": product_id},
    )
    assert create_resp.status_code == 200
    report_id = create_resp.json()["report_id"]

    get_resp = await ctx.client.get(
        f"/api/v1/fit/reports/{report_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_resp.status_code == 200
    assert get_resp.json()["report_id"] == report_id

    fb_resp = await ctx.client.post(
        f"/api/v1/fit/reports/{report_id}/feedback",
        headers={"Authorization": f"Bearer {token}"},
        json={"fit_feedback": "too_small", "region_note": "Göğüs kısmı hafif dar"},
    )
    assert fb_resp.status_code == 201, fb_resp.text
    fb_body = fb_resp.json()
    assert fb_body["report_id"] == report_id
    assert fb_body["fit_feedback"] == "too_small"
    assert fb_body["region_note"] == "Göğüs kısmı hafif dar"
