"""F10-2 & F10-4: Digital Wardrobe CRUD, cursor pagination, and side-by-side comparison."""

import base64
import hashlib
import json
import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import and_, delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.errors import AppError
from app.db.session import get_db_session
from app.models.auth import User
from app.models.fit import FitReport
from app.models.product import Product
from app.models.tryon import TryOnJob
from app.models.wardrobe import SavedOutfit, WardrobeItem
from app.schemas.fit import FitWarningItem, RegionFitDetail
from app.schemas.outfit import OutfitSeason
from app.schemas.product import FabricComponent
from app.schemas.wardrobe import (
    RegionalCompareDiff,
    WardrobeCategoryGroup,
    WardrobeCompareResponse,
    WardrobeCompareSide,
    WardrobeFitSummary,
    WardrobeItemResponse,
    WardrobeListResponse,
    WardrobeProductSnapshot,
    WardrobeUpdateRequest,
    WardrobeUpsertRequest,
)
from app.services.fit.categories import normalize_category
from app.services.fit.warnings_engine import collect_warnings
from app.services.outfits.outfit_rules import infer_season
from app.services.storage import ObjectStorage, get_object_storage

router = APIRouter(prefix="/api/v1/wardrobe", tags=["wardrobe"])

PRESIGNED_COMPARE_TTL_SECONDS = 900  # 15 minutes

_REGION_ORDER: tuple[str, ...] = ("chest", "waist", "hip", "shoulder", "inseam", "length")
_REGION_LABELS_TR: dict[str, str] = {
    "chest": "Göğüs",
    "waist": "Bel",
    "hip": "Kalça",
    "shoulder": "Omuz",
    "inseam": "İç Bacak",
    "length": "Boy",
}
_STRETCH_LABELS_TR: dict[str, str] = {
    "none": "Esnemez",
    "low": "Hafif Esnek",
    "high": "Yüksek Esnek",
}


def _compute_snapshot_hash(snapshot: WardrobeProductSnapshot) -> str:
    canonical = json.dumps(
        {
            "title": snapshot.title.strip().lower(),
            "category": snapshot.category.strip().lower(),
            "brand": (snapshot.brand or "").strip().lower(),
            "fit": snapshot.fit,
            "season_tags": sorted(t.strip().lower() for t in snapshot.season_tags),
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:32]


def _product_to_snapshot(product: Product) -> WardrobeProductSnapshot:
    return WardrobeProductSnapshot(
        product_id=str(product.id),
        title=product.title,
        brand=product.brand,
        category=product.category,
        image_url=product.image_url,
        price=product.price,
        currency=product.currency,
        fabric=[FabricComponent.model_validate(f) for f in (product.fabric_json or [])],
        fit=product.fit,  # type: ignore[arg-type]
        stretch=product.stretch,  # type: ignore[arg-type]
        season_tags=list(product.season_tags_json or []),
    )


def _merge_snapshots(
    base: WardrobeProductSnapshot,
    incoming: WardrobeProductSnapshot | None,
) -> WardrobeProductSnapshot:
    if incoming is None:
        return base
    return WardrobeProductSnapshot(
        product_id=incoming.product_id or base.product_id,
        title=incoming.title or base.title,
        brand=incoming.brand if incoming.brand is not None else base.brand,
        category=incoming.category or base.category,
        image_url=incoming.image_url if incoming.image_url is not None else base.image_url,
        price=incoming.price if incoming.price is not None else base.price,
        currency=incoming.currency if incoming.currency is not None else base.currency,
        fabric=incoming.fabric if incoming.fabric else base.fabric,
        fit=incoming.fit if incoming.fit is not None else base.fit,
        stretch=incoming.stretch if incoming.stretch is not None else base.stretch,
        season_tags=incoming.season_tags if incoming.season_tags else base.season_tags,
    )


def _encode_cursor(updated_at: datetime, item_id: uuid.UUID) -> str:
    dt_utc = (
        updated_at.replace(tzinfo=UTC)
        if updated_at.tzinfo is None
        else updated_at.astimezone(UTC)
    )
    payload = json.dumps({"ts": dt_utc.isoformat(), "id": str(item_id)}, separators=(",", ":"))
    return base64.urlsafe_b64encode(payload.encode("utf-8")).decode("ascii").rstrip("=")


def _decode_cursor(raw_cursor: str) -> tuple[datetime, uuid.UUID]:
    padded = raw_cursor + "=" * (-len(raw_cursor) % 4)
    try:
        decoded = base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8")
        data = json.loads(decoded)
        ts = datetime.fromisoformat(str(data["ts"]))
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=UTC)
        else:
            ts = ts.astimezone(UTC)
        item_uuid = uuid.UUID(str(data["id"]))
        return ts, item_uuid
    except Exception as exc:
        raise AppError(
            code="INVALID_CURSOR",
            message="Sayfalama anahtarı (cursor) geçersiz.",
            status_code=422,
        ) from exc


def _normalize_category_filter(raw_filter: str) -> WardrobeCategoryGroup:
    cleaned = raw_filter.strip().lower()
    aliases: dict[str, WardrobeCategoryGroup] = {
        "upper": "upper",
        "üst": "upper",
        "ust": "upper",
        "lower": "lower",
        "alt": "lower",
        "dress": "dress",
        "elbise": "dress",
        "outerwear": "outerwear",
        "dış giyim": "outerwear",
        "dis giyim": "outerwear",
        "dis_giyim": "outerwear",
    }
    if cleaned in aliases:
        return aliases[cleaned]
    cat, _ = normalize_category(cleaned)
    return cat


async def _verify_owned_fit_report(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    fit_report_id: uuid.UUID,
) -> FitReport:
    report = (
        await session.execute(select(FitReport).where(FitReport.id == fit_report_id))
    ).scalar_one_or_none()
    if report is None:
        raise AppError(
            code="FIT_REPORT_NOT_FOUND",
            message="Beden uyum raporu bulunamadı.",
            status_code=404,
        )
    if report.user_id != user_id:
        raise AppError(
            code="FORBIDDEN_RESOURCE_ACCESS",
            message="Başka bir kullanıcıya ait beden raporunu bağlayamazsınız.",
            status_code=403,
        )
    return report


async def _verify_owned_tryon_job(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    tryon_job_id: uuid.UUID,
) -> TryOnJob:
    job = (
        await session.execute(select(TryOnJob).where(TryOnJob.id == tryon_job_id))
    ).scalar_one_or_none()
    if job is None:
        raise AppError(
            code="TRYON_JOB_NOT_FOUND",
            message="Sanal kabin kaydı bulunamadı.",
            status_code=404,
        )
    if job.user_id != user_id:
        raise AppError(
            code="FORBIDDEN_RESOURCE_ACCESS",
            message="Başka bir kullanıcıya ait sanal kabin çıktısını bağlayamazsınız.",
            status_code=403,
        )
    return job


async def _resolve_fit_report_for_item(
    session: AsyncSession,
    *,
    item: WardrobeItem,
) -> FitReport | None:
    if item.fit_report_id is not None:
        linked = (
            await session.execute(
                select(FitReport).where(
                    FitReport.id == item.fit_report_id,
                    FitReport.user_id == item.user_id,
                )
            )
        ).scalar_one_or_none()
        if linked is not None:
            return linked

    return (
        await session.execute(
            select(FitReport)
            .where(
                FitReport.user_id == item.user_id,
                FitReport.product_hash == item.product_hash,
            )
            .order_by(FitReport.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()


async def _resolve_done_tryon_for_item(
    session: AsyncSession,
    *,
    item: WardrobeItem,
) -> TryOnJob | None:
    if item.latest_tryon_job_id is not None:
        linked = (
            await session.execute(
                select(TryOnJob).where(
                    TryOnJob.id == item.latest_tryon_job_id,
                    TryOnJob.user_id == item.user_id,
                    TryOnJob.status == "done",
                )
            )
        ).scalar_one_or_none()
        if linked is not None:
            return linked

    return (
        await session.execute(
            select(TryOnJob)
            .where(
                TryOnJob.user_id == item.user_id,
                TryOnJob.product_hash == item.product_hash,
                TryOnJob.status == "done",
            )
            .order_by(TryOnJob.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()


def _fit_report_to_summary(report: FitReport) -> WardrobeFitSummary:
    region_json = report.region_fit_json or {}
    recommended_raw = region_json.get("recommended", {})
    reasons_json = report.reasons_json or {}
    return WardrobeFitSummary(
        report_id=str(report.id),
        recommended_size=report.recommended_size,
        alternative_size=report.alternative_size,
        is_estimated_chart=report.is_estimated_chart,
        score=report.score,
        region_fit={
            region: RegionFitDetail.model_validate(detail)
            for region, detail in recommended_raw.items()
        },
        warnings=[FitWarningItem.model_validate(w) for w in (report.warnings_json or [])],
        size_advice=str(reasons_json.get("size_advice", "")),
    )


async def _fresh_tryon_presigned(
    storage: ObjectStorage,
    *,
    user_id: uuid.UUID,
    job: TryOnJob | None,
) -> tuple[str | None, int | None]:
    if job is None or not job.result_object_key:
        return None, None
    if not await storage.object_exists(job.result_object_key):
        return None, None
    url, ttl = await storage.create_presigned_download_url(
        requesting_user_id=user_id,
        object_key=job.result_object_key,
        expires_in_seconds=PRESIGNED_COMPARE_TTL_SECONDS,
    )
    return url, ttl


async def _to_wardrobe_item_response(
    session: AsyncSession,
    storage: ObjectStorage,
    item: WardrobeItem,
    *,
    upserted: bool = False,
) -> WardrobeItemResponse:
    snapshot = WardrobeProductSnapshot.model_validate(item.product_snapshot_json)
    fit_report = await _resolve_fit_report_for_item(session, item=item)
    tryon_job = await _resolve_done_tryon_for_item(session, item=item)
    preview_url, preview_ttl = await _fresh_tryon_presigned(
        storage,
        user_id=item.user_id,
        job=tryon_job,
    )
    return WardrobeItemResponse(
        id=str(item.id),
        product_id=snapshot.product_id,
        product_hash=item.product_hash,
        category_group=item.category_group,  # type: ignore[arg-type]
        product_snapshot=snapshot,
        fit_report_id=str(fit_report.id) if fit_report is not None else (
            str(item.fit_report_id) if item.fit_report_id else None
        ),
        fit_summary=_fit_report_to_summary(fit_report) if fit_report is not None else None,
        latest_tryon_job_id=str(tryon_job.id) if tryon_job is not None else (
            str(item.latest_tryon_job_id) if item.latest_tryon_job_id else None
        ),
        tryon_preview_url=preview_url,
        tryon_expires_in_seconds=preview_ttl,
        personal_note=item.personal_note,
        season_tag=item.season_tag,  # type: ignore[arg-type]
        is_favorite=item.is_favorite,
        upserted=upserted,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


def _format_fabric_summary_tr(snapshot: WardrobeProductSnapshot) -> str:
    parts: list[str] = []
    if snapshot.fabric:
        fiber_parts: list[str] = []
        for comp in snapshot.fabric[:3]:
            if comp.pct is not None:
                pct_val = int(comp.pct) if float(comp.pct).is_integer() else round(comp.pct, 1)
                fiber_parts.append(f"%{pct_val} {comp.name}")
            else:
                fiber_parts.append(comp.name)
        parts.append(", ".join(fiber_parts))
    else:
        parts.append("Kumaş bilgisi belirtilmemiş")

    if snapshot.stretch:
        parts.append(_STRETCH_LABELS_TR.get(snapshot.stretch, snapshot.stretch))
    return " · ".join(parts)


def _fallback_warnings_for_snapshot(snapshot: WardrobeProductSnapshot) -> list[FitWarningItem]:
    raw_warnings = collect_warnings(
        fabric=snapshot.fabric,
        stretch=snapshot.stretch or "none",
        title=snapshot.title,
        hem_class=None,
    )
    return [
        FitWarningItem(
            code=w.code,
            severity=w.severity,
            message_tr=w.message_tr,
        )
        for w in raw_warnings
    ]


async def _build_compare_side(
    session: AsyncSession,
    storage: ObjectStorage,
    item: WardrobeItem,
) -> WardrobeCompareSide:
    snapshot = WardrobeProductSnapshot.model_validate(item.product_snapshot_json)
    fit_report = await _resolve_fit_report_for_item(session, item=item)
    tryon_job = await _resolve_done_tryon_for_item(session, item=item)
    presigned_url, ttl = await _fresh_tryon_presigned(
        storage,
        user_id=item.user_id,
        job=tryon_job,
    )

    if fit_report is not None:
        summary = _fit_report_to_summary(fit_report)
        fit_score: int | None = summary.score
        recommended_size: str | None = summary.recommended_size
        alternative_size: str | None = summary.alternative_size
        is_estimated = summary.is_estimated_chart
        region_fit = summary.region_fit
        warnings = summary.warnings or _fallback_warnings_for_snapshot(snapshot)
    else:
        fit_score = None
        recommended_size = None
        alternative_size = None
        is_estimated = False
        region_fit = {}
        warnings = _fallback_warnings_for_snapshot(snapshot)

    return WardrobeCompareSide(
        wardrobe_item_id=str(item.id),
        product_hash=item.product_hash,
        category_group=item.category_group,  # type: ignore[arg-type]
        product_snapshot=snapshot,
        personal_note=item.personal_note,
        season_tag=item.season_tag,  # type: ignore[arg-type]
        is_favorite=item.is_favorite,
        fit_score=fit_score,
        recommended_size=recommended_size,
        alternative_size=alternative_size,
        is_estimated_chart=is_estimated,
        region_fit=region_fit,
        fabric_summary_tr=_format_fabric_summary_tr(snapshot),
        warnings=warnings,
        tryon_job_id=str(tryon_job.id) if tryon_job is not None else None,
        tryon_presigned_url=presigned_url,
        tryon_expires_in_seconds=ttl,
    )


def _build_regional_deltas(
    left_regions: dict[str, RegionFitDetail],
    right_regions: dict[str, RegionFitDetail],
) -> list[RegionalCompareDiff]:
    all_keys = list(_REGION_ORDER)
    for key in (*left_regions.keys(), *right_regions.keys()):
        if key not in all_keys:
            all_keys.append(key)

    diffs: list[RegionalCompareDiff] = []
    for region in all_keys:
        l_detail = left_regions.get(region)
        r_detail = right_regions.get(region)
        if l_detail is None and r_detail is None:
            continue
        diff_cm = (
            round(l_detail.delta_cm - r_detail.delta_cm, 2)
            if l_detail is not None and r_detail is not None
            else None
        )
        diffs.append(
            RegionalCompareDiff(
                region=region,
                region_label_tr=_REGION_LABELS_TR.get(region, region),
                left_delta_cm=l_detail.delta_cm if l_detail else None,
                left_label=l_detail.label if l_detail else None,
                right_delta_cm=r_detail.delta_cm if r_detail else None,
                right_label=r_detail.label if r_detail else None,
                difference_cm=diff_cm,
            )
        )
    return diffs


def _build_compare_summary_tr(
    left: WardrobeCompareSide,
    right: WardrobeCompareSide,
) -> tuple[int | None, str]:
    if left.fit_score is not None and right.fit_score is not None:
        delta = left.fit_score - right.fit_score
        if delta > 0:
            return (
                delta,
                f"{left.product_snapshot.title[:48]} uyum skorunda +{delta} puan önde "
                f"({left.fit_score} vs {right.fit_score}).",
            )
        if delta < 0:
            return (
                delta,
                f"{right.product_snapshot.title[:48]} uyum skorunda +{abs(delta)} puan önde "
                f"({right.fit_score} vs {left.fit_score}).",
            )
        return (
            0,
            f"Her iki ürün de aynı uyum skoruna ({left.fit_score}/100) sahip; "
            "kumaş ve mevsim uyarılarına göre seçim yapabilirsiniz.",
        )
    if left.fit_score is not None:
        return None, "Yalnızca sol ürün için hesaplanmış beden raporu bulunuyor."
    if right.fit_score is not None:
        return None, "Yalnızca sağ ürün için hesaplanmış beden raporu bulunuyor."
    return (
        None,
        "Her iki ürün için henüz beden raporu oluşturulmamış; kumaş özellikleri karşılaştırıldı.",
    )


@router.post("", response_model=WardrobeItemResponse)
async def upsert_wardrobe_item(
    payload: WardrobeUpsertRequest,
    response: Response,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    storage: Annotated[ObjectStorage, Depends(get_object_storage)],
) -> WardrobeItemResponse:
    product_row: Product | None = None
    if payload.product_id is not None:
        product_row = (
            await session.execute(select(Product).where(Product.id == payload.product_id))
        ).scalar_one_or_none()
        if product_row is None and payload.product_snapshot is None:
            raise AppError(
                code="PRODUCT_NOT_FOUND",
                message="Ürün kaydı bulunamadı.",
                status_code=404,
            )
    elif payload.product_hash is not None:
        product_row = (
            await session.execute(
                select(Product).where(Product.product_hash == payload.product_hash)
            )
        ).scalar_one_or_none()
        if product_row is None and payload.product_snapshot is None:
            raise AppError(
                code="PRODUCT_NOT_FOUND",
                message="Ürün kaydı bulunamadı.",
                status_code=404,
            )

    if product_row is None and payload.product_snapshot is None:
        raise AppError(
            code="VALIDATION_ERROR",
            message=(
                "Gardıroba eklemek için product_id, product_hash "
                "veya product_snapshot gereklidir."
            ),
            status_code=422,
        )

    if product_row is not None:
        resolved_hash = payload.product_hash or product_row.product_hash
        resolved_snapshot = _merge_snapshots(
            _product_to_snapshot(product_row),
            payload.product_snapshot,
        )
    else:
        assert payload.product_snapshot is not None
        resolved_snapshot = payload.product_snapshot
        resolved_hash = payload.product_hash or _compute_snapshot_hash(resolved_snapshot)

    verified_report: FitReport | None = None
    if payload.fit_report_id is not None:
        verified_report = await _verify_owned_fit_report(
            session,
            user_id=current_user.id,
            fit_report_id=payload.fit_report_id,
        )

    verified_job: TryOnJob | None = None
    if payload.latest_tryon_job_id is not None:
        verified_job = await _verify_owned_tryon_job(
            session,
            user_id=current_user.id,
            tryon_job_id=payload.latest_tryon_job_id,
        )

    category_group, _ = normalize_category(
        resolved_snapshot.category,
        title=resolved_snapshot.title,
    )
    now = datetime.now(UTC)

    existing = (
        await session.execute(
            select(WardrobeItem).where(
                WardrobeItem.user_id == current_user.id,
                WardrobeItem.product_hash == resolved_hash,
            )
        )
    ).scalar_one_or_none()

    if existing is not None:
        prev_snapshot = WardrobeProductSnapshot.model_validate(existing.product_snapshot_json)
        merged_snapshot = _merge_snapshots(prev_snapshot, resolved_snapshot)
        existing.product_snapshot_json = merged_snapshot.model_dump(mode="json")
        existing.category_group, _ = normalize_category(
            merged_snapshot.category,
            title=merged_snapshot.title,
        )
        if verified_report is not None:
            existing.fit_report_id = verified_report.id
        if verified_job is not None:
            existing.latest_tryon_job_id = verified_job.id
        if payload.personal_note is not None:
            existing.personal_note = payload.personal_note.strip()
        if payload.season_tag is not None:
            existing.season_tag = payload.season_tag
        if payload.is_favorite is not None:
            existing.is_favorite = payload.is_favorite
        existing.updated_at = now
        await session.commit()
        await session.refresh(existing)
        response.status_code = status.HTTP_200_OK
        return await _to_wardrobe_item_response(session, storage, existing, upserted=True)

    # Auto-link user's latest fit report / completed VTON job for this product_hash if available
    auto_fit_id: uuid.UUID | None = verified_report.id if verified_report else None
    if auto_fit_id is None:
        latest_fit = (
            await session.execute(
                select(FitReport.id)
                .where(
                    FitReport.user_id == current_user.id,
                    FitReport.product_hash == resolved_hash,
                )
                .order_by(FitReport.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        auto_fit_id = latest_fit

    auto_job_id: uuid.UUID | None = verified_job.id if verified_job else None
    if auto_job_id is None:
        latest_job = (
            await session.execute(
                select(TryOnJob.id)
                .where(
                    TryOnJob.user_id == current_user.id,
                    TryOnJob.product_hash == resolved_hash,
                    TryOnJob.status == "done",
                )
                .order_by(TryOnJob.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        auto_job_id = latest_job

    inferred_season: OutfitSeason = infer_season(
        resolved_snapshot.season_tags,
        requested_season=payload.season_tag,
    )
    new_item = WardrobeItem(
        user_id=current_user.id,
        product_hash=resolved_hash,
        category_group=category_group,
        product_snapshot_json=resolved_snapshot.model_dump(mode="json"),
        fit_report_id=auto_fit_id,
        latest_tryon_job_id=auto_job_id,
        personal_note=(payload.personal_note or "").strip(),
        season_tag=inferred_season,
        is_favorite=bool(payload.is_favorite) if payload.is_favorite is not None else False,
        created_at=now,
        updated_at=now,
    )
    session.add(new_item)
    await session.commit()
    await session.refresh(new_item)
    response.status_code = status.HTTP_201_CREATED
    return await _to_wardrobe_item_response(session, storage, new_item, upserted=False)


@router.get("", response_model=WardrobeListResponse)
async def list_wardrobe_items(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    storage: Annotated[ObjectStorage, Depends(get_object_storage)],
    category: Annotated[str | None, Query()] = None,
    is_favorite: Annotated[bool | None, Query()] = None,
    season_tag: Annotated[OutfitSeason | None, Query()] = None,
    cursor: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> WardrobeListResponse:
    conditions: list[Any] = [WardrobeItem.user_id == current_user.id]

    if category is not None and category.strip():
        normalized_cat = _normalize_category_filter(category)
        conditions.append(WardrobeItem.category_group == normalized_cat)

    if is_favorite is not None:
        conditions.append(WardrobeItem.is_favorite.is_(is_favorite))

    if season_tag is not None:
        conditions.append(WardrobeItem.season_tag == season_tag)

    if cursor is not None and cursor.strip():
        cursor_ts, cursor_id = _decode_cursor(cursor.strip())
        conditions.append(
            or_(
                WardrobeItem.updated_at < cursor_ts,
                and_(
                    WardrobeItem.updated_at == cursor_ts,
                    WardrobeItem.id < cursor_id,
                ),
            )
        )

    stmt = (
        select(WardrobeItem)
        .where(*conditions)
        .order_by(WardrobeItem.updated_at.desc(), WardrobeItem.id.desc())
        .limit(limit + 1)
    )
    rows = list((await session.execute(stmt)).scalars().all())
    has_more = len(rows) > limit
    page_rows = rows[:limit]

    items = [
        await _to_wardrobe_item_response(session, storage, row, upserted=False)
        for row in page_rows
    ]
    next_cursor = (
        _encode_cursor(page_rows[-1].updated_at, page_rows[-1].id)
        if has_more and page_rows
        else None
    )
    return WardrobeListResponse(
        items=items,
        next_cursor=next_cursor,
        has_more=has_more,
    )


@router.get("/compare", response_model=WardrobeCompareResponse)
async def compare_wardrobe_items(
    left_id: Annotated[uuid.UUID, Query(...)],
    right_id: Annotated[uuid.UUID, Query(...)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    storage: Annotated[ObjectStorage, Depends(get_object_storage)],
) -> WardrobeCompareResponse:
    if left_id == right_id:
        raise AppError(
            code="COMPARE_SAME_ITEM",
            message="Yan yana kıyaslama için iki farklı gardırop ürünü seçmelisiniz.",
            status_code=422,
        )

    rows = (
        await session.execute(
            select(WardrobeItem).where(
                WardrobeItem.user_id == current_user.id,
                WardrobeItem.id.in_([left_id, right_id]),
            )
        )
    ).scalars().all()
    by_id = {row.id: row for row in rows}
    left_item = by_id.get(left_id)
    right_item = by_id.get(right_id)
    if left_item is None or right_item is None:
        raise AppError(
            code="WARDROBE_ITEM_NOT_FOUND",
            message="Kıyaslanmak istenen gardırop öğesi bulunamadı.",
            status_code=404,
        )

    left_side = await _build_compare_side(session, storage, left_item)
    right_side = await _build_compare_side(session, storage, right_item)
    regional_deltas = _build_regional_deltas(left_side.region_fit, right_side.region_fit)
    score_delta, summary_tr = _build_compare_summary_tr(left_side, right_side)

    return WardrobeCompareResponse(
        left=left_side,
        right=right_side,
        score_delta=score_delta,
        regional_deltas=regional_deltas,
        summary_tr=summary_tr,
    )


@router.patch("/{item_id}", response_model=WardrobeItemResponse)
async def update_wardrobe_item(
    item_id: uuid.UUID,
    payload: WardrobeUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    storage: Annotated[ObjectStorage, Depends(get_object_storage)],
) -> WardrobeItemResponse:
    item = (
        await session.execute(
            select(WardrobeItem).where(
                WardrobeItem.id == item_id,
                WardrobeItem.user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if item is None:
        raise AppError(
            code="WARDROBE_ITEM_NOT_FOUND",
            message="Gardırop öğesi bulunamadı.",
            status_code=404,
        )

    if payload.fit_report_id is not None:
        verified_report = await _verify_owned_fit_report(
            session,
            user_id=current_user.id,
            fit_report_id=payload.fit_report_id,
        )
        item.fit_report_id = verified_report.id

    if payload.latest_tryon_job_id is not None:
        verified_job = await _verify_owned_tryon_job(
            session,
            user_id=current_user.id,
            tryon_job_id=payload.latest_tryon_job_id,
        )
        item.latest_tryon_job_id = verified_job.id

    if payload.is_favorite is not None:
        item.is_favorite = payload.is_favorite
    if payload.personal_note is not None:
        item.personal_note = payload.personal_note.strip()
    if payload.season_tag is not None:
        item.season_tag = payload.season_tag

    item.updated_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(item)
    return await _to_wardrobe_item_response(session, storage, item, upserted=False)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_wardrobe_item(
    item_id: uuid.UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> Response:
    item = (
        await session.execute(
            select(WardrobeItem).where(
                WardrobeItem.id == item_id,
                WardrobeItem.user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if item is None:
        raise AppError(
            code="WARDROBE_ITEM_NOT_FOUND",
            message="Gardırop öğesi bulunamadı.",
            status_code=404,
        )

    # Explicit child delete ensures SQLite (without PRAGMA foreign_keys) matches Postgres CASCADE
    await session.execute(
        delete(SavedOutfit).where(SavedOutfit.anchor_wardrobe_item_id == item.id)
    )
    await session.delete(item)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
