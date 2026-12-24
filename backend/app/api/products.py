import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, Query, UploadFile
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai_engine.client import ProductAIExtractor, get_product_ai_extractor
from app.api.deps import get_current_user
from app.core.config import settings
from app.core.errors import AppError
from app.db.session import get_db_session
from app.models.auth import User
from app.models.product import Product
from app.schemas.product import (
    FabricComponent,
    ParsedProductPayload,
    ProductParseLinkRequest,
    ProductSummary,
    ProductUpdateRequest,
    SizeChartEntry,
)
from app.services.product_cache import ProductCache, get_product_cache
from app.services.product_parser import (
    compute_confirmation_status,
    extract_plain_text,
    parse_html_structured,
    prepare_screenshot_and_hash,
)
from app.services.rate_limit import RateLimiter, get_rate_limiter
from app.services.ssrf import (
    SafePageFetcher,
    compute_url_hash,
    get_safe_page_fetcher,
    normalize_product_url,
)

router = APIRouter(prefix="/api/v1/products", tags=["products"])


def _product_to_summary(product: Product, *, cache_hit: bool) -> ProductSummary:
    fabric = [FabricComponent.model_validate(item) for item in (product.fabric_json or [])]
    size_chart = {
        size: SizeChartEntry.model_validate(entry)
        for size, entry in (product.size_chart_json or {}).items()
    }
    parsed = ParsedProductPayload(
        title=product.title,
        brand=product.brand,
        category=product.category,
        image_url=product.image_url,
        price=product.price,
        currency=product.currency,
        fabric=fabric,
        fit=product.fit,  # type: ignore[arg-type]
        neckline=product.neckline,
        length=product.length,
        rise=product.rise,
        stretch=product.stretch,  # type: ignore[arg-type]
        size_chart=size_chart,
        season_tags=list(product.season_tags_json or []),
        source=product.source,  # type: ignore[arg-type]
        confidence=product.confidence,
    )
    needs_confirmation, missing_fields = compute_confirmation_status(parsed)
    return ProductSummary(
        id=str(product.id),
        product_hash=product.product_hash,
        needs_user_confirmation=needs_confirmation,
        missing_fields=missing_fields,
        cache_hit=cache_hit,
        updated_at=product.updated_at,
        **parsed.model_dump(),
    )


def _summary_from_cache(cached: dict[str, Any]) -> ProductSummary:
    data = dict(cached)
    data["cache_hit"] = True
    return ProductSummary.model_validate(data)


async def _write_cache(cache: ProductCache, key: str, summary: ProductSummary) -> None:
    payload = summary.model_dump(mode="json")
    payload["cache_hit"] = False
    await cache.set(key, payload, settings.product_cache_ttl_seconds)


async def _check_daily_quota(rate_limiter: RateLimiter, user_id: uuid.UUID) -> None:
    await rate_limiter.check(
        f"product_parse:{user_id}",
        limit=settings.product_parse_daily_limit,
        window_seconds=86400,
    )


async def _persist_product(
    session: AsyncSession,
    *,
    product_hash: str,
    user_id: uuid.UUID,
    normalized_url: str | None,
    parsed: ParsedProductPayload,
) -> Product:
    product = Product(
        product_hash=product_hash,
        created_by_user_id=user_id,
        normalized_url=normalized_url,
        title=parsed.title,
        brand=parsed.brand,
        category=parsed.category,
        image_url=parsed.image_url,
        price=parsed.price,
        currency=parsed.currency,
        fabric_json=[c.model_dump() for c in parsed.fabric],
        fit=parsed.fit,
        neckline=parsed.neckline,
        length=parsed.length,
        rise=parsed.rise,
        stretch=parsed.stretch,
        size_chart_json={k: v.model_dump() for k, v in parsed.size_chart.items()},
        season_tags_json=list(parsed.season_tags),
        source=parsed.source,
        confidence=parsed.confidence,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    session.add(product)
    await session.commit()
    await session.refresh(product)
    return product


@router.post("/parse-link", response_model=ProductSummary)
async def parse_product_link(
    payload: ProductParseLinkRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    page_fetcher: Annotated[SafePageFetcher, Depends(get_safe_page_fetcher)],
    ai_extractor: Annotated[ProductAIExtractor, Depends(get_product_ai_extractor)],
    product_cache: Annotated[ProductCache, Depends(get_product_cache)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
) -> ProductSummary:
    await _check_daily_quota(rate_limiter, current_user.id)

    initial_normalized = normalize_product_url(str(payload.url))
    initial_hash = compute_url_hash(initial_normalized)

    cached = await product_cache.get(initial_hash)
    if cached is not None:
        return _summary_from_cache(cached)

    existing = (
        await session.execute(select(Product).where(Product.product_hash == initial_hash))
    ).scalar_one_or_none()
    if existing is not None:
        summary = _product_to_summary(existing, cache_hit=True)
        await _write_cache(product_cache, initial_hash, summary)
        return summary

    fetched = await page_fetcher.fetch_html(initial_normalized)
    final_hash = compute_url_hash(fetched.final_url)

    if final_hash != initial_hash:
        cached_final = await product_cache.get(final_hash)
        if cached_final is not None:
            return _summary_from_cache(cached_final)
        existing_final = (
            await session.execute(select(Product).where(Product.product_hash == final_hash))
        ).scalar_one_or_none()
        if existing_final is not None:
            summary = _product_to_summary(existing_final, cache_hit=True)
            await _write_cache(product_cache, final_hash, summary)
            await _write_cache(product_cache, initial_hash, summary)
            return summary

    parsed = parse_html_structured(fetched.body, fetched.final_url)
    if parsed is None:
        plain_text = extract_plain_text(fetched.body.decode("utf-8", errors="replace"))
        parsed = await ai_extractor.extract_from_text(plain_text, fetched.final_url)

    product = await _persist_product(
        session,
        product_hash=final_hash,
        user_id=current_user.id,
        normalized_url=fetched.final_url,
        parsed=parsed,
    )
    summary = _product_to_summary(product, cache_hit=False)
    await _write_cache(product_cache, final_hash, summary)
    if initial_hash != final_hash:
        await _write_cache(product_cache, initial_hash, summary)
    return summary


@router.post("/parse-screenshot", response_model=ProductSummary)
async def parse_product_screenshot(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    ai_extractor: Annotated[ProductAIExtractor, Depends(get_product_ai_extractor)],
    product_cache: Annotated[ProductCache, Depends(get_product_cache)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
    file: Annotated[UploadFile, File(...)],
) -> ProductSummary:
    await _check_daily_quota(rate_limiter, current_user.id)

    raw_bytes = await file.read()
    processed_webp, phash = prepare_screenshot_and_hash(raw_bytes)

    cached = await product_cache.get(phash)
    if cached is not None:
        return _summary_from_cache(cached)

    existing = (
        await session.execute(select(Product).where(Product.product_hash == phash))
    ).scalar_one_or_none()
    if existing is not None:
        summary = _product_to_summary(existing, cache_hit=True)
        await _write_cache(product_cache, phash, summary)
        return summary

    parsed = await ai_extractor.extract_from_screenshot(processed_webp)
    product = await _persist_product(
        session,
        product_hash=phash,
        user_id=current_user.id,
        normalized_url=None,
        parsed=parsed,
    )
    summary = _product_to_summary(product, cache_hit=False)
    await _write_cache(product_cache, phash, summary)
    return summary


class ProductHistoryResponse(BaseModel):
    items: list[ProductSummary]


def _parse_product_uuid(product_id: str) -> uuid.UUID:
    try:
        return uuid.UUID(product_id)
    except ValueError as exc:
        raise AppError(
            code="PRODUCT_NOT_FOUND",
            message="Ürün bulunamadı.",
            status_code=404,
        ) from exc


@router.get("/history", response_model=ProductHistoryResponse)
async def list_my_product_history(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ProductHistoryResponse:
    """F13-2: Strictly owner-scoped parsed product history."""
    stmt = (
        select(Product)
        .where(Product.created_by_user_id == current_user.id)
        .order_by(Product.updated_at.desc(), Product.id.desc())
        .limit(limit)
    )
    rows = list((await session.execute(stmt)).scalars().all())
    return ProductHistoryResponse(
        items=[_product_to_summary(row, cache_hit=True) for row in rows]
    )


@router.get("/{product_id}", response_model=ProductSummary)
async def get_product(
    product_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ProductSummary:
    uid = _parse_product_uuid(product_id)
    product = (await session.execute(select(Product).where(Product.id == uid))).scalar_one_or_none()
    if product is None:
        raise AppError(
            code="PRODUCT_NOT_FOUND",
            message="Ürün bulunamadı.",
            status_code=404,
        )
    # Private user-uploaded screenshots (without public marketplace URL) are owner-only
    if (
        product.normalized_url is None
        and product.created_by_user_id is not None
        and product.created_by_user_id != current_user.id
    ):
        raise AppError(
            code="FORBIDDEN",
            message="Bu özel ekran görüntüsü kaydına erişim yetkiniz bulunmuyor.",
            status_code=403,
        )
    return _product_to_summary(product, cache_hit=False)


@router.patch("/{product_id}", response_model=ProductSummary)
async def update_product(
    product_id: str,
    payload: ProductUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    product_cache: Annotated[ProductCache, Depends(get_product_cache)],
) -> ProductSummary:
    uid = _parse_product_uuid(product_id)
    product = (await session.execute(select(Product).where(Product.id == uid))).scalar_one_or_none()
    if product is None:
        raise AppError(
            code="PRODUCT_NOT_FOUND",
            message="Ürün bulunamadı.",
            status_code=404,
        )
    if product.created_by_user_id is not None and product.created_by_user_id != current_user.id:
        raise AppError(
            code="FORBIDDEN",
            message="Başka bir kullanıcıya ait ürün kaydını düzenleyemezsiniz.",
            status_code=403,
        )

    updates = payload.model_dump(exclude_unset=True)
    if "title" in updates and updates["title"] is not None:
        product.title = updates["title"]
    if "brand" in updates:
        product.brand = updates["brand"]
    if "category" in updates and updates["category"] is not None:
        product.category = updates["category"]
    if "fabric" in updates and updates["fabric"] is not None:
        product.fabric_json = [c.model_dump() for c in payload.fabric or []]
    if "fit" in updates:
        product.fit = updates["fit"]
    if "neckline" in updates:
        product.neckline = updates["neckline"]
    if "length" in updates:
        product.length = updates["length"]
    if "rise" in updates:
        product.rise = updates["rise"]
    if "stretch" in updates:
        product.stretch = updates["stretch"]
    if "season_tags" in updates and updates["season_tags"] is not None:
        product.season_tags_json = list(updates["season_tags"])

    product.source = "user_edited"
    product.confidence = 1.0
    product.updated_at = datetime.now(UTC)

    await session.commit()
    await session.refresh(product)

    summary = _product_to_summary(product, cache_hit=False)
    await _write_cache(product_cache, product.product_hash, summary)
    return summary
