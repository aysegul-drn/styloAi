from collections.abc import AsyncGenerator
from typing import Any
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.ai_engine.outfit_query_generator import (
    GeneratedOutfitQueries,
    GeneratedSlotQuery,
    OutfitQueryClient,
    OutfitQueryService,
    get_outfit_query_service,
)
from app.db.base import Base
from app.db.session import get_db_session
from app.main import create_app
from app.models.product import Product
from app.schemas.outfit import AFFILIATE_DISCLOSURE_TR, PRICE_DISPLAY_TR
from app.services.notifications import ConsoleSmsProvider, get_sms_provider
from app.services.outfits.color_harmony import (
    build_color_harmony_plan,
    hsl_to_rgb_hex,
    rgb_hex_to_hsl,
)
from app.services.outfits.marketplaces import MarketplaceTemplate, build_marketplace_links
from app.services.outfits.outfit_cache import InMemoryOutfitCache, get_outfit_cache
from app.services.outfits.outfit_rules import infer_season, select_complementary_slots
from app.services.rate_limit import InMemoryRateLimiter, get_rate_limiter


class SpyOutfitLLMClient(OutfitQueryClient):
    def __init__(self, mode: str = "ok") -> None:
        self.mode = mode
        self.calls = 0
        self.last_payload: dict[str, Any] | None = None

    async def generate_queries(self, payload: dict[str, Any]) -> GeneratedOutfitQueries:
        self.calls += 1
        self.last_payload = payload
        if self.mode == "timeout":
            raise httpx.TimeoutException("LLM timeout")
        if self.mode == "invalid_slots":
            return GeneratedOutfitQueries(
                items=[
                    GeneratedSlotQuery(
                        slot="shoes",
                        search_query_tr="siyah deri loafer ayakkabı",
                        rationale_tr="Kombinin dengeli tamamlayıcısıdır.",
                    ),
                    GeneratedSlotQuery(
                        slot="shoes",
                        search_query_tr="ekru topuklu ayakkabı",
                        rationale_tr="Alternatif ayakkabı seçeneğidir.",
                    ),
                    GeneratedSlotQuery(
                        slot="shoes",
                        search_query_tr="vizon süet bot",
                        rationale_tr="Kışlık alternatif seçeneğidir.",
                    ),
                ]
            )
        slots = [item["slot"] for item in payload["hedef_yuvalar"]]
        return GeneratedOutfitQueries(
            items=[
                GeneratedSlotQuery(
                    slot=slot,
                    search_query_tr="yüksek bel ekru keten bol paça pantolon",
                    rationale_tr="Renk ve doku dengesiyle günlük şıklığı tamamlar.",
                )
                for slot in slots
            ]
        )


class Faz9TestContext:
    def __init__(
        self,
        client: AsyncClient,
        llm: SpyOutfitLLMClient,
        cache: InMemoryOutfitCache,
        session_maker: async_sessionmaker[AsyncSession],
    ) -> None:
        self.client = client
        self.llm = llm
        self.cache = cache
        self.session_maker = session_maker


@pytest.fixture
async def ctx() -> AsyncGenerator[Faz9TestContext, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    spy_llm = SpyOutfitLLMClient(mode="ok")
    cache = InMemoryOutfitCache()
    limiter = InMemoryRateLimiter()
    sms_provider = ConsoleSmsProvider()

    app = create_app()

    async def _override_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_maker() as session:
            yield session

    app.dependency_overrides[get_db_session] = _override_db
    app.dependency_overrides[get_outfit_query_service] = lambda: OutfitQueryService(
        llm_client=spy_llm
    )
    app.dependency_overrides[get_outfit_cache] = lambda: cache
    app.dependency_overrides[get_rate_limiter] = lambda: limiter
    app.dependency_overrides[get_sms_provider] = lambda: sms_provider

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield Faz9TestContext(client=client, llm=spy_llm, cache=cache, session_maker=session_maker)

    await engine.dispose()


async def _register_and_auth_headers(
    client: AsyncClient, email: str = "faz9@stylo.ai"
) -> dict[str, str]:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Deniz",
            "last_name": "Kaya",
            "email": email,
            "password": "StrongPassword!123",
            "is_adult_confirmed": True,
            "consents": [
                {"type": "kvkk_aydinlatma", "version": "v1.0", "granted": True},
                {"type": "acik_riza_foto", "version": "v1.0", "granted": True},
                {"type": "yurtdisi_aktarim_ai", "version": "v1.0", "granted": True},
            ],
        },
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_hsl_roundtrip_and_color_harmony_plan() -> None:
    for hx in ("#A83232", "#1F2F4E", "#8C5A3C", "#F3EDE2"):
        h, s, light = rgb_hex_to_hsl(hx)
        assert 0.0 <= h < 360.0
        assert 0.0 <= s <= 1.0
        assert 0.0 <= light <= 1.0
        rebuilt = hsl_to_rgb_hex(h, s, light)
        assert rebuilt.startswith("#") and len(rebuilt) == 7

    neutral_plan = build_color_harmony_plan(
        "toprak",
        title="Toprak Keten Gömlek",
        slots=["lower", "shoes", "bag"],
        occasion="casual",
    )
    assert neutral_plan.is_neutral is True
    assert "Toprak" in neutral_plan.slot_recommendations["lower"].harmony_label_tr
    assert "Ekru" in neutral_plan.slot_recommendations["lower"].harmony_label_tr

    color_plan = build_color_harmony_plan(
        "kırmızı",
        title="Kırmızı Midi Elbise",
        slots=["shoes", "bag", "outerwear"],
        occasion="evening",
    )
    assert color_plan.is_neutral is False
    assert color_plan.slot_recommendations["outerwear"].harmony_type == "complementary"
    assert color_plan.slot_recommendations["shoes"].harmony_type == "capsule_neutral"
    assert color_plan.slot_recommendations["bag"].harmony_type == "analogous"


def test_slot_selection_matrix_all_four_categories() -> None:
    upper_summer = [
        r.slot for r in select_complementary_slots("upper", occasion="casual", season="yaz")
    ]
    assert upper_summer == ["lower", "shoes", "bag"]

    upper_winter = [
        r.slot for r in select_complementary_slots("upper", occasion="casual", season="kis")
    ]
    assert upper_winter == ["lower", "shoes", "outerwear"]

    lower_office = [
        r.slot for r in select_complementary_slots("lower", occasion="office", season="mevsimlik")
    ]
    assert lower_office == ["upper", "shoes", "outerwear"]

    lower_evening = [
        r.slot for r in select_complementary_slots("lower", occasion="evening", season="yaz")
    ]
    assert lower_evening == ["upper", "shoes", "bag"]

    dress_slots = [
        r.slot for r in select_complementary_slots("dress", occasion="evening", season="yaz")
    ]
    assert dress_slots == ["shoes", "bag", "outerwear"]

    outer_slots = [
        r.slot for r in select_complementary_slots("outerwear", occasion="casual", season="kis")
    ]
    assert outer_slots == ["upper", "lower", "shoes"]

    assert infer_season(["ilkbahar-yaz", "keten"]) == "yaz"
    assert infer_season(["sonbahar-kış", "yün"]) == "kis"
    assert infer_season([]) == "mevsimlik"


def test_marketplace_links_encoding_price_policy_and_affiliate() -> None:
    query = "ekru keten bol paça pantolon"
    templates = (
        MarketplaceTemplate(
            store_id="trendyol",
            store_name="Trendyol",
            web_search_template="https://www.trendyol.com/sr?q={query}",
            app_deep_link_template="ty://?Page=Search&Query={query}",
            affiliate_query_param="utm_source=styloai&aff=123",
        ),
    )

    non_aff = build_marketplace_links(query, affiliate_enabled=False, templates=templates)
    assert len(non_aff) == 1
    assert non_aff[0].is_affiliate is False
    assert non_aff[0].affiliate_disclosure_tr is None
    assert non_aff[0].price_display == PRICE_DISPLAY_TR
    parsed_non_aff = urlparse(non_aff[0].web_fallback_url)
    assert parse_qs(parsed_non_aff.query)["q"] == [query]
    assert "aff" not in parse_qs(parsed_non_aff.query)

    aff = build_marketplace_links(query, affiliate_enabled=True, templates=templates)
    assert aff[0].is_affiliate is True
    assert aff[0].affiliate_disclosure_tr == AFFILIATE_DISCLOSURE_TR
    parsed_aff = urlparse(aff[0].web_fallback_url)
    assert parse_qs(parsed_aff.query)["utm_source"] == ["styloai"]
    assert parse_qs(parsed_aff.query)["aff"] == ["123"]
    assert aff[0].app_deep_link.startswith("ty://?Page=Search&Query=")


async def test_recommend_endpoint_llm_cache_and_fallback(ctx: Faz9TestContext) -> None:
    headers = await _register_and_auth_headers(ctx.client)

    async with ctx.session_maker() as session:
        product = Product(
            product_hash="hash_lacivert_gomlek_001",
            title="Lacivert Keten Gömlek",
            brand="Stylo",
            category="upper",
            fit="regular",
            fabric_json=[{"name": "keten", "pct": 100.0}],
            size_chart_json={},
            season_tags_json=["yaz"],
            source="link_jsonld",
            confidence=0.95,
        )
        session.add(product)
        await session.commit()

    # First call: cache miss, LLM used, 3 items, Turkish payload keys only (no PII)
    resp1 = await ctx.client.post(
        "/api/v1/outfits/recommend",
        headers=headers,
        json={"product_hash": "hash_lacivert_gomlek_001", "occasion": "casual"},
    )
    assert resp1.status_code == 200, resp1.text
    data1 = resp1.json()
    assert data1["cache_hit"] is False
    assert data1["query_source"] == "llm"
    assert data1["anchor_category"] == "upper"
    assert data1["dominant_color"] == "lacivert"
    assert len(data1["items"]) == 3
    for item in data1["items"]:
        assert item["price_display"] == PRICE_DISPLAY_TR
        assert len(item["search_query_tr"].split()) <= 6
        assert len(item["marketplace_links"]) >= 2
    assert ctx.llm.calls == 1
    assert set(ctx.llm.last_payload.keys()) == {
        "ana_urun_ozeti",
        "hedef_yuvalar",
        "hedef_renkler",
        "ortam",
    }

    # Second call with same (product_hash, occasion): cache hit, no extra LLM call
    resp2 = await ctx.client.post(
        "/api/v1/outfits/recommend",
        headers=headers,
        json={"product_hash": "hash_lacivert_gomlek_001", "occasion": "casual"},
    )
    assert resp2.status_code == 200
    assert resp2.json()["cache_hit"] is True
    assert ctx.llm.calls == 1

    # Different occasion with LLM timeout -> deterministic fallback
    ctx.llm.mode = "timeout"
    resp3 = await ctx.client.post(
        "/api/v1/outfits/recommend",
        headers=headers,
        json={"product_hash": "hash_lacivert_gomlek_001", "occasion": "office"},
    )
    assert resp3.status_code == 200
    data3 = resp3.json()
    assert data3["query_source"] == "fallback"
    assert len(data3["items"]) == 3
    assert data3["items"][0]["search_query_tr"]

    # Inline product payload supported without DB record
    resp4 = await ctx.client.post(
        "/api/v1/outfits/recommend",
        headers=headers,
        json={
            "product": {
                "title": "Siyah Blazer Ceket",
                "category": "outerwear",
                "season_tags": ["kış"],
                "source": "user_edited",
                "confidence": 1.0,
            },
            "occasion": "office",
        },
    )
    assert resp4.status_code == 200
    assert resp4.json()["anchor_category"] == "outerwear"
    assert [i["slot"] for i in resp4.json()["items"]] == ["upper", "lower", "shoes"]

    # Missing product_hash -> 404 standard error envelope
    resp_404 = await ctx.client.post(
        "/api/v1/outfits/recommend",
        headers=headers,
        json={"product_hash": "nonexistent_hash_999", "occasion": "casual"},
    )
    assert resp_404.status_code == 404
    assert resp_404.json()["error"]["code"] == "PRODUCT_NOT_FOUND"

    # Neither product_hash nor product -> 422 standard error envelope
    resp_422 = await ctx.client.post(
        "/api/v1/outfits/recommend",
        headers=headers,
        json={"occasion": "casual"},
    )
    assert resp_422.status_code == 422
    assert resp_422.json()["error"]["code"] == "VALIDATION_ERROR"
