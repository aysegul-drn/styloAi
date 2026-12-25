"""F9-5 & F10-3: Outfit recommendation and saved outfit endpoints."""

import hashlib
import json
import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai_engine.outfit_query_generator import (
    OutfitQueryService,
    get_outfit_query_service,
)
from app.api.deps import get_current_user
from app.core.errors import AppError
from app.db.session import get_db_session
from app.models.auth import User
from app.models.product import Product
from app.models.wardrobe import SavedOutfit, WardrobeItem
from app.schemas.outfit import (
    PRICE_DISPLAY_TR,
    OutfitOccasion,
    OutfitRecommendRequest,
    OutfitRecommendResponse,
    OutfitSuggestionCard,
    SavedOutfitCreateRequest,
    SavedOutfitListResponse,
    SavedOutfitResponse,
)
from app.schemas.product import FabricComponent, ParsedProductPayload
from app.services.cost_telemetry import get_cost_telemetry_service
from app.services.fit.categories import normalize_category
from app.services.outfits.color_harmony import build_color_harmony_plan
from app.services.outfits.marketplaces import build_marketplace_links
from app.services.outfits.outfit_cache import (
    OUTFIT_CACHE_TTL_SECONDS,
    OutfitCache,
    get_outfit_cache,
)
from app.services.outfits.outfit_rules import infer_season, select_complementary_slots

router = APIRouter(prefix="/api/v1/outfits", tags=["outfits"])


def _compute_inline_product_hash(product: ParsedProductPayload) -> str:
    canonical = json.dumps(
        {
            "title": product.title.strip().lower(),
            "category": product.category.strip().lower(),
            "brand": (product.brand or "").strip().lower(),
            "fit": product.fit,
            "season_tags": sorted(t.strip().lower() for t in product.season_tags),
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:32]


def _product_model_to_payload(product: Product) -> ParsedProductPayload:
    return ParsedProductPayload(
        title=product.title,
        brand=product.brand,
        category=product.category,
        image_url=product.image_url,
        price=product.price,
        currency=product.currency,
        fabric=[FabricComponent.model_validate(item) for item in (product.fabric_json or [])],
        fit=product.fit,  # type: ignore[arg-type]
        neckline=product.neckline,
        length=product.length,
        rise=product.rise,
        stretch=product.stretch,  # type: ignore[arg-type]
        season_tags=list(product.season_tags_json or []),
        source=product.source,  # type: ignore[arg-type]
        confidence=product.confidence,
    )


def _build_anchor_summary(
    product: ParsedProductPayload,
    *,
    anchor_category: str,
    dominant_color: str,
    season: str,
) -> dict[str, Any]:
    fabric_names = [item.name for item in product.fabric[:3]]
    return {
        "kategori": anchor_category,
        "baslik": product.title[:120],
        "kalip": product.fit or "regular",
        "kumas": fabric_names,
        "renk": dominant_color,
        "mevsim": season,
    }


@router.post("/recommend", response_model=OutfitRecommendResponse)
async def recommend_outfits(
    payload: OutfitRecommendRequest,
    _: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    cache: Annotated[OutfitCache, Depends(get_outfit_cache)],
    query_service: Annotated[OutfitQueryService, Depends(get_outfit_query_service)],
) -> OutfitRecommendResponse:
    product_payload: ParsedProductPayload
    resolved_hash: str

    if payload.product is not None:
        product_payload = payload.product
        resolved_hash = payload.product_hash or _compute_inline_product_hash(product_payload)
    elif payload.product_hash:
        product = (
            await session.execute(
                select(Product).where(Product.product_hash == payload.product_hash)
            )
        ).scalar_one_or_none()
        if product is None:
            raise AppError(
                code="PRODUCT_NOT_FOUND",
                message="Ürün kaydı bulunamadı.",
                status_code=404,
            )
        product_payload = _product_model_to_payload(product)
        resolved_hash = product.product_hash
    else:
        raise AppError(
            code="VALIDATION_ERROR",
            message="product_hash veya product alanlarından en az biri gönderilmelidir.",
            status_code=422,
        )

    # Check 7-day cache keyed by (product_hash, occasion) when default season is used.
    if payload.season is None:
        cached = await cache.get(resolved_hash, payload.occasion)
        if cached is not None:
            cached["cache_hit"] = True
            await get_cost_telemetry_service().record_usage(
                provider="outfit_llm",
                operation="outfit_recommend_cache",
                cache_hit=True,
                explicit_cost_usd=0.0,
            )
            return OutfitRecommendResponse.model_validate(cached)

    anchor_category, _ = normalize_category(product_payload.category, title=product_payload.title)
    season = infer_season(product_payload.season_tags, requested_season=payload.season)
    slot_rules = select_complementary_slots(
        anchor_category,
        occasion=payload.occasion,
        season=season,
    )
    color_plan = build_color_harmony_plan(
        payload.dominant_color,
        title=product_payload.title,
        slots=[rule.slot for rule in slot_rules],
        occasion=payload.occasion,
    )
    anchor_summary = _build_anchor_summary(
        product_payload,
        anchor_category=anchor_category,
        dominant_color=color_plan.dominant_color,
        season=season,
    )

    generated_queries, query_source = await query_service.generate(
        anchor_summary=anchor_summary,
        slot_rules=slot_rules,
        color_recs=color_plan.slot_recommendations,
        occasion=payload.occasion,
        season=season,
    )

    cards: list[OutfitSuggestionCard] = []
    for rule in slot_rules:
        color_rec = color_plan.slot_recommendations[rule.slot]
        gen = generated_queries[rule.slot]
        links = build_marketplace_links(gen.search_query_tr)
        any_affiliate = any(link.is_affiliate for link in links)
        disclosure = next(
            (link.affiliate_disclosure_tr for link in links if link.affiliate_disclosure_tr),
            None,
        )
        cards.append(
            OutfitSuggestionCard(
                slot=rule.slot,
                category_label_tr=rule.category_label_tr,
                harmony_type=color_rec.harmony_type,
                harmony_label_tr=color_rec.harmony_label_tr,
                target_colors=list(color_rec.target_colors),
                primary_hex=color_rec.primary_hex,
                search_query_tr=gen.search_query_tr,
                rationale_tr=gen.rationale_tr,
                price_display=PRICE_DISPLAY_TR,
                is_affiliate=any_affiliate,
                affiliate_disclosure_tr=disclosure,
                marketplace_links=links,
            )
        )

    response = OutfitRecommendResponse(
        product_hash=resolved_hash,
        anchor_category=anchor_category,
        dominant_color=color_plan.dominant_color,
        anchor_hex=color_plan.anchor_hex,
        occasion=payload.occasion,
        season=season,
        query_source=query_source,
        cache_hit=False,
        items=cards,
    )

    if payload.season is None:
        cache_payload = response.model_dump(mode="json")
        cache_payload["cache_hit"] = False
        await cache.set(
            resolved_hash,
            payload.occasion,
            cache_payload,
            ttl_seconds=OUTFIT_CACHE_TTL_SECONDS,
        )

    return response


def _to_saved_outfit_response(
    saved: SavedOutfit,
    anchor_item: WardrobeItem | None,
) -> SavedOutfitResponse:
    anchor_title: str | None = None
    anchor_cat: str | None = None
    if anchor_item is not None:
        raw_title = (anchor_item.product_snapshot_json or {}).get("title")
        anchor_title = str(raw_title) if raw_title else None
        anchor_cat = anchor_item.category_group

    return SavedOutfitResponse(
        id=str(saved.id),
        title=saved.title,
        anchor_wardrobe_item_id=str(saved.anchor_wardrobe_item_id),
        anchor_title=anchor_title,
        anchor_category_group=anchor_cat,  # type: ignore[arg-type]
        suggestions=[
            OutfitSuggestionCard.model_validate(card)
            for card in (saved.suggestions_snapshot_json or [])
        ],
        occasion=saved.occasion,  # type: ignore[arg-type]
        is_favorite=saved.is_favorite,
        created_at=saved.created_at,
    )


@router.post(
    "/saved",
    response_model=SavedOutfitResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_saved_outfit(
    payload: SavedOutfitCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> SavedOutfitResponse:
    anchor_item = (
        await session.execute(
            select(WardrobeItem).where(
                WardrobeItem.id == payload.anchor_wardrobe_item_id,
                WardrobeItem.user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if anchor_item is None:
        raise AppError(
            code="WARDROBE_ITEM_NOT_FOUND",
            message="Kombinin bağlanacağı gardırop öğesi bulunamadı.",
            status_code=404,
        )

    cleaned_title = payload.title.strip()
    if not cleaned_title:
        raise AppError(
            code="VALIDATION_ERROR",
            message="Kombin başlığı boş bırakılamaz.",
            status_code=422,
        )

    saved = SavedOutfit(
        user_id=current_user.id,
        title=cleaned_title,
        anchor_wardrobe_item_id=anchor_item.id,
        suggestions_snapshot_json=[s.model_dump(mode="json") for s in payload.suggestions],
        occasion=payload.occasion,
        is_favorite=payload.is_favorite,
        created_at=datetime.now(UTC),
    )
    session.add(saved)
    await session.commit()
    await session.refresh(saved)
    return _to_saved_outfit_response(saved, anchor_item)


@router.get("/saved", response_model=SavedOutfitListResponse)
async def list_saved_outfits(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    occasion: Annotated[OutfitOccasion | None, Query()] = None,
    is_favorite: Annotated[bool | None, Query()] = None,
) -> SavedOutfitListResponse:
    conditions: list[Any] = [SavedOutfit.user_id == current_user.id]
    if occasion is not None:
        conditions.append(SavedOutfit.occasion == occasion)
    if is_favorite is not None:
        conditions.append(SavedOutfit.is_favorite.is_(is_favorite))

    rows = (
        await session.execute(
            select(SavedOutfit, WardrobeItem)
            .outerjoin(WardrobeItem, WardrobeItem.id == SavedOutfit.anchor_wardrobe_item_id)
            .where(*conditions)
            .order_by(SavedOutfit.created_at.desc(), SavedOutfit.id.desc())
        )
    ).all()

    return SavedOutfitListResponse(
        items=[_to_saved_outfit_response(saved, anchor) for saved, anchor in rows]
    )


@router.delete("/saved/{outfit_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_saved_outfit(
    outfit_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> Response:
    saved = (
        await session.execute(
            select(SavedOutfit).where(
                SavedOutfit.id == outfit_id,
                SavedOutfit.user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if saved is None:
        raise AppError(
            code="SAVED_OUTFIT_NOT_FOUND",
            message="Kayıtlı kombin bulunamadı.",
            status_code=404,
        )

    await session.delete(saved)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
