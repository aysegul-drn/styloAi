import io
from collections.abc import AsyncGenerator

import httpx
import pytest
from httpx import ASGITransport, AsyncClient
from PIL import Image, ImageDraw
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.ai_engine.client import ProductAIExtractor, get_product_ai_extractor
from app.core.config import settings
from app.db.base import Base
from app.db.session import get_db_session
from app.main import create_app
from app.schemas.product import FabricComponent, ParsedProductPayload
from app.services.notifications import ConsoleSmsProvider, get_sms_provider
from app.services.product_cache import InMemoryProductCache, get_product_cache
from app.services.rate_limit import InMemoryRateLimiter, get_rate_limiter
from app.services.ssrf import (
    FetchedPage,
    HttpxSafePageFetcher,
    SafePageFetcher,
    get_safe_page_fetcher,
    normalize_product_url,
    resolve_and_validate_host,
)


class SpyAIExtractor(ProductAIExtractor):
    def __init__(self) -> None:
        self.text_calls = 0
        self.screenshot_calls = 0

    async def extract_from_text(self, page_text: str, url: str) -> ParsedProductPayload:
        self.text_calls += 1
        return ParsedProductPayload(
            title="Keten Karışımlı Gömlek",
            brand="Zara",
            category="gomlek",
            fabric=[
                FabricComponent(name="Keten", pct=55.0),
                FabricComponent(name="Pamuk", pct=45.0),
            ],
            fit="regular",
            stretch="none",
            source="link_llm",
            confidence=0.82,
        )

    async def extract_from_screenshot(self, image_bytes: bytes) -> ParsedProductPayload:
        self.screenshot_calls += 1
        return ParsedProductPayload(
            title="Trendyol Ekru Oversize Tişört",
            brand="TrendyolMilla",
            category="tisort",
            price=349.90,
            currency="TRY",
            fabric=[],
            fit=None,
            source="screenshot_vision",
            confidence=0.58,
        )


class FakePageFetcher(SafePageFetcher):
    def __init__(self, pages: dict[str, FetchedPage]) -> None:
        self.pages = pages
        self.calls = 0

    async def fetch_html(self, url: str) -> FetchedPage:
        self.calls += 1
        normalized = normalize_product_url(url)
        if normalized not in self.pages:
            raise AssertionError(f"Unexpected URL fetch: {normalized}")
        return self.pages[normalized]


class Faz3TestContext:
    def __init__(
        self,
        client: AsyncClient,
        ai: SpyAIExtractor,
        fetcher: FakePageFetcher,
        cache: InMemoryProductCache,
        limiter: InMemoryRateLimiter,
    ) -> None:
        self.client = client
        self.ai = ai
        self.fetcher = fetcher
        self.cache = cache
        self.limiter = limiter


def _make_screenshot(size: tuple[int, int] = (1600, 1200), fmt: str = "PNG") -> bytes:
    img = Image.new("RGB", size, (245, 242, 238))
    draw = ImageDraw.Draw(img)
    draw.rectangle([200, 150, size[0] - 200, size[1] - 250], fill=(35, 65, 110))
    draw.rectangle([300, 220, size[0] - 300, 340], fill=(220, 220, 225))
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


@pytest.fixture
async def ctx() -> AsyncGenerator[Faz3TestContext, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    limiter = InMemoryRateLimiter()
    cache = InMemoryProductCache()
    ai = SpyAIExtractor()

    trendyol_url = "https://www.trendyol.com/mavi/regular-fit-tisort-p-12345"
    hepsiburada_url = "https://www.hepsiburada.com/koton-slim-fit-gomlek-p-999"
    llm_fallback_url = "https://www.zara.com/tr/tr/keten-gomlek-p111.html"

    trendyol_html = """
    <html><head>
      <script type="application/ld+json">
      {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": "Mavi Regular Fit %95 Pamuk %5 Elastan Bisiklet Yaka Tişört",
        "brand": {"@type": "Brand", "name": "Mavi"},
        "image": "https://cdn.dsmcdn.com/ty1/product.jpg",
        "description": "Regular Fit kesim, %95 Pamuk %5 Elastan kumaş.",
        "offers": {"@type": "Offer", "price": "499.99", "priceCurrency": "TRY"}
      }
      </script>
    </head><body></body></html>
    """.encode()

    hepsiburada_html = """
    <html><head>
      <meta property="og:title" content="Koton Slim Fit V Yaka Gömlek" />
      <meta property="og:description" content="Slim Fit %100 Pamuk gömlek" />
      <meta property="og:image" content="https://productimages.hepsiburada.net/s/1.jpg" />
      <meta property="product:price:amount" content="699.50" />
      <meta property="product:price:currency" content="TRY" />
    </head><body></body></html>
    """.encode()

    llm_html = b"<html><body><div>Keten gomlek urun sayfasi</div></body></html>"

    fetcher = FakePageFetcher(
        pages={
            trendyol_url: FetchedPage(trendyol_url, "text/html", trendyol_html),
            hepsiburada_url: FetchedPage(hepsiburada_url, "text/html", hepsiburada_html),
            llm_fallback_url: FetchedPage(llm_fallback_url, "text/html", llm_html),
        }
    )

    app = create_app()

    async def override_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = override_db
    app.dependency_overrides[get_rate_limiter] = lambda: limiter
    app.dependency_overrides[get_sms_provider] = lambda: ConsoleSmsProvider()
    app.dependency_overrides[get_product_cache] = lambda: cache
    app.dependency_overrides[get_product_ai_extractor] = lambda: ai
    app.dependency_overrides[get_safe_page_fetcher] = lambda: fetcher

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield Faz3TestContext(client=client, ai=ai, fetcher=fetcher, cache=cache, limiter=limiter)

    await engine.dispose()


async def _register_and_auth_headers(client: AsyncClient) -> dict[str, str]:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Deniz",
            "last_name": "Yılmaz",
            "email": "deniz.faz3@example.com",
            "phone": "+905551112233",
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
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_ssrf_blocks_private_loopback_metadata_redirects_and_dns_rebinding() -> None:
    # 1. Raw IP & non-HTTPS & non-allowlisted domain
    with pytest.raises(Exception) as exc1:
        normalize_product_url("http://www.trendyol.com/p-1")
    assert getattr(exc1.value, "code", "") == "INVALID_PRODUCT_URL"

    for bad_ip_url in [
        "https://127.0.0.1/admin",
        "https://169.254.169.254/latest/meta-data/",
        "https://[::1]/secret",
    ]:
        with pytest.raises(Exception) as exc_ip:
            normalize_product_url(bad_ip_url)
        assert getattr(exc_ip.value, "code", "") == "SSRF_BLOCKED"

    with pytest.raises(Exception) as exc_dom:
        normalize_product_url("https://evil-trendyol.com/p-1")
    assert getattr(exc_dom.value, "code", "") == "DOMAIN_NOT_ALLOWED"

    # 2. DNS resolution returning private / loopback / metadata / IPv4-mapped IPv6
    for forbidden_ip in [
        "127.0.0.1",
        "169.254.169.254",
        "10.0.0.5",
        "192.168.1.1",
        "::1",
        "::ffff:169.254.169.254",
    ]:
        with pytest.raises(Exception) as exc_dns:
            await resolve_and_validate_host(
                "www.trendyol.com",
                resolver=lambda _h, _p, ip=forbidden_ip: [ip],
            )
        assert getattr(exc_dns.value, "code", "") == "SSRF_BLOCKED"

    # 3. Redirect to metadata / loopback IP blocked at redirect step
    async def redirect_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            302,
            headers={"Location": "https://169.254.169.254/latest/meta-data/"},
        )

    fetcher_redirect = HttpxSafePageFetcher(
        dns_resolver=lambda _h, _p: ["93.184.216.34"],
        transport=httpx.MockTransport(redirect_handler),
    )
    with pytest.raises(Exception) as exc_redir:
        await fetcher_redirect.fetch_html("https://ty.gl/short-link")
    assert getattr(exc_redir.value, "code", "") == "SSRF_BLOCKED"

    # 4. DNS rebinding resistance: resolver returns public IP first, then 127.0.0.1 if re-queried;
    # HttpxSafePageFetcher pins the validated IP directly into the request URL.
    call_count = 0
    seen_request_hosts: list[str] = []

    def rebinding_resolver(_h: str, _p: int) -> list[str]:
        nonlocal call_count
        call_count += 1
        return ["93.184.216.34"] if call_count == 1 else ["127.0.0.1"]

    async def pinned_handler(request: httpx.Request) -> httpx.Response:
        seen_request_hosts.append(str(request.url.host))
        assert request.headers["Host"] == "www.trendyol.com"
        assert request.extensions.get("sni_hostname") == "www.trendyol.com"
        return httpx.Response(200, text="<html><title>OK</title></html>")

    fetcher_pinned = HttpxSafePageFetcher(
        dns_resolver=rebinding_resolver,
        transport=httpx.MockTransport(pinned_handler),
    )
    page = await fetcher_pinned.fetch_html("https://www.trendyol.com/urun-p-1?utm_source=ig")
    assert seen_request_hosts == ["93.184.216.34"]
    assert page.final_url == "https://www.trendyol.com/urun-p-1"


@pytest.mark.asyncio
async def test_parse_link_jsonld_og_llm_and_cache_hit(ctx: Faz3TestContext) -> None:
    headers = await _register_and_auth_headers(ctx.client)

    # Trendyol JSON-LD
    r1 = await ctx.client.post(
        "/api/v1/products/parse-link",
        headers=headers,
        json={"url": "https://www.trendyol.com/mavi/regular-fit-tisort-p-12345?utm_source=share&boutiqueId=55"},
    )
    assert r1.status_code == 200, r1.text
    d1 = r1.json()
    assert d1["source"] == "link_jsonld"
    assert d1["brand"] == "Mavi"
    assert d1["category"] == "tisort"
    assert d1["fit"] == "regular"
    assert d1["stretch"] == "high"
    assert d1["price"] == 499.99
    assert d1["currency"] == "TRY"
    assert d1["cache_hit"] is False
    assert d1["needs_user_confirmation"] is False

    # Hepsiburada OG
    r2 = await ctx.client.post(
        "/api/v1/products/parse-link",
        headers=headers,
        json={"url": "https://www.hepsiburada.com/koton-slim-fit-gomlek-p-999?fbclid=abc"},
    )
    assert r2.status_code == 200, r2.text
    d2 = r2.json()
    assert d2["source"] == "link_og"
    assert d2["category"] == "gomlek"
    assert d2["fit"] == "slim"
    assert d2["price"] == 699.5

    # LLM fallback when JSON-LD & OG are absent, then second call hits cache without AI
    r3 = await ctx.client.post(
        "/api/v1/products/parse-link",
        headers=headers,
        json={"url": "https://www.zara.com/tr/tr/keten-gomlek-p111.html?utm_medium=social"},
    )
    assert r3.status_code == 200, r3.text
    assert r3.json()["source"] == "link_llm"
    assert ctx.ai.text_calls == 1
    assert ctx.fetcher.calls == 3

    r4 = await ctx.client.post(
        "/api/v1/products/parse-link",
        headers=headers,
        json={"url": "https://www.zara.com/tr/tr/keten-gomlek-p111.html?gclid=xyz"},
    )
    assert r4.status_code == 200, r4.text
    assert r4.json()["cache_hit"] is True
    assert ctx.ai.text_calls == 1
    assert ctx.fetcher.calls == 3


@pytest.mark.asyncio
async def test_parse_screenshot_cache_low_confidence_and_user_edit(ctx: Faz3TestContext) -> None:
    headers = await _register_and_auth_headers(ctx.client)
    png_bytes = _make_screenshot((1800, 1200), fmt="PNG")

    r1 = await ctx.client.post(
        "/api/v1/products/parse-screenshot",
        headers=headers,
        files={"file": ("trendyol.png", png_bytes, "image/png")},
    )
    assert r1.status_code == 200, r1.text
    d1 = r1.json()
    assert d1["source"] == "screenshot_vision"
    assert d1["cache_hit"] is False
    assert d1["needs_user_confirmation"] is True
    assert set(d1["missing_fields"]) == {"fabric", "fit"}
    assert ctx.ai.screenshot_calls == 1

    # Re-upload same screenshot as JPEG (different encoding) -> pHash cache hit, AI not called
    jpg_bytes = _make_screenshot((1800, 1200), fmt="JPEG")
    r2 = await ctx.client.post(
        "/api/v1/products/parse-screenshot",
        headers=headers,
        files={"file": ("trendyol.jpg", jpg_bytes, "image/jpeg")},
    )
    assert r2.status_code == 200, r2.text
    assert r2.json()["cache_hit"] is True
    assert ctx.ai.screenshot_calls == 1

    # User confirms/edits missing fabric & fit via PATCH
    product_id = d1["id"]
    r_patch = await ctx.client.patch(
        f"/api/v1/products/{product_id}",
        headers=headers,
        json={
            "fabric": [{"name": "Pamuk", "pct": 100.0}],
            "fit": "oversize",
            "stretch": "none",
        },
    )
    assert r_patch.status_code == 200, r_patch.text
    edited = r_patch.json()
    assert edited["source"] == "user_edited"
    assert edited["confidence"] == 1.0
    assert edited["needs_user_confirmation"] is False
    assert edited["missing_fields"] == []
    assert edited["fit"] == "oversize"

    r_get = await ctx.client.get(f"/api/v1/products/{product_id}", headers=headers)
    assert r_get.status_code == 200
    assert r_get.json()["fit"] == "oversize"


@pytest.mark.asyncio
async def test_daily_quota_rate_limit(
    ctx: Faz3TestContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers = await _register_and_auth_headers(ctx.client)
    monkeypatch.setattr(settings, "product_parse_daily_limit", 2)

    for _ in range(2):
        ok = await ctx.client.post(
            "/api/v1/products/parse-link",
            headers=headers,
            json={"url": "https://www.trendyol.com/mavi/regular-fit-tisort-p-12345"},
        )
        assert ok.status_code == 200

    blocked = await ctx.client.post(
        "/api/v1/products/parse-link",
        headers=headers,
        json={"url": "https://www.trendyol.com/mavi/regular-fit-tisort-p-12345"},
    )
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"
