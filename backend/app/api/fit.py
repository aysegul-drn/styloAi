import hashlib
import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai_engine.fit_explainer import FitExplanationService, get_fit_explanation_service
from app.api.deps import get_current_user
from app.core.errors import AppError
from app.db.session import get_db_session
from app.models.auth import User
from app.models.body import BodyProfile
from app.models.fit import FitFeedback, FitReport
from app.models.product import Product
from app.schemas.fit import (
    FitExplanation,
    FitFeedbackRequest,
    FitFeedbackResponse,
    FitReportRequest,
    FitReportResponse,
    FitWarningItem,
    RegionFitDetail,
)
from app.schemas.product import FabricComponent, ParsedProductPayload, SizeChartEntry
from app.services.cost_telemetry import get_cost_telemetry_service
from app.services.fit.fit_engine import FitResult, evaluate_fit
from app.services.fit.report_cache import (
    FIT_REPORT_CACHE_TTL_SECONDS,
    FitReportCache,
    get_fit_report_cache,
)
from app.services.shape import BodyShapeType

router = APIRouter(prefix="/api/v1/fit", tags=["fit"])


def compute_profile_version(profile: BodyProfile) -> str:
    canonical = "|".join(
        [
            f"{profile.height_cm:.2f}",
            f"{profile.weight_kg:.2f}",
            f"{profile.chest_cm:.2f}",
            f"{profile.waist_cm:.2f}",
            f"{profile.hip_cm:.2f}",
            f"{profile.shoulder_cm:.2f}" if profile.shoulder_cm is not None else "none",
            f"{profile.inseam_cm:.2f}" if profile.inseam_cm is not None else "none",
            profile.body_shape_type,
        ]
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]


def _product_to_parsed_payload(product: Product) -> ParsedProductPayload:
    fabric = [FabricComponent.model_validate(item) for item in (product.fabric_json or [])]
    size_chart = {
        size: SizeChartEntry.model_validate(entry)
        for size, entry in (product.size_chart_json or {}).items()
    }
    return ParsedProductPayload(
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


def _body_profile_to_dict(profile: BodyProfile) -> dict[str, Any]:
    data: dict[str, Any] = {
        "height_cm": profile.height_cm,
        "weight_kg": profile.weight_kg,
        "chest_cm": profile.chest_cm,
        "waist_cm": profile.waist_cm,
        "hip_cm": profile.hip_cm,
    }
    if profile.shoulder_cm is not None:
        data["shoulder_cm"] = profile.shoulder_cm
    if profile.inseam_cm is not None:
        data["inseam_cm"] = profile.inseam_cm
    return data


def _build_region_fit_payload(fit_result: FitResult) -> dict[str, Any]:
    recommended = {
        region: {
            "delta_cm": fit_result.deltas_cm[region],
            "label": fit_result.region_labels[region],
        }
        for region in fit_result.region_labels
    }
    by_size: dict[str, dict[str, dict[str, Any]]] = {}
    size_scores: dict[str, int] = {}
    for candidate in fit_result.candidate_evaluations:
        by_size[candidate.size] = {
            r.region: {"delta_cm": r.delta_cm, "label": r.label}
            for r in candidate.regions
        }
        size_scores[candidate.size] = candidate.score_breakdown.score
    return {
        "recommended": recommended,
        "by_size": by_size,
        "size_scores": size_scores,
    }


def _report_to_response(report: FitReport, *, cache_hit: bool) -> FitReportResponse:
    region_json = report.region_fit_json or {}
    recommended_raw = region_json.get("recommended", {})
    by_size_raw = region_json.get("by_size", {})
    size_scores_raw = region_json.get("size_scores", {})
    reasons_json = report.reasons_json or {}

    return FitReportResponse(
        report_id=str(report.id),
        product_id=str(report.product_id),
        product_hash=report.product_hash,
        profile_version=report.profile_version,
        recommended_size=report.recommended_size,
        alternative_size=report.alternative_size,
        alternative_reason_code=report.alternative_reason_code,
        is_estimated_chart=report.is_estimated_chart,
        size_scheme=report.size_scheme,
        score=report.score,
        region_fit={
            region: RegionFitDetail.model_validate(detail)
            for region, detail in recommended_raw.items()
        },
        size_regions={
            size: {
                region: RegionFitDetail.model_validate(detail)
                for region, detail in regions.items()
            }
            for size, regions in by_size_raw.items()
        },
        size_scores={size: int(score) for size, score in size_scores_raw.items()},
        warnings=[
            FitWarningItem.model_validate(item) for item in (report.warnings_json or [])
        ],
        explanation=FitExplanation(
            why_it_fits=list(reasons_json.get("why_it_fits", [])),
            watch_outs=list(reasons_json.get("watch_outs", [])),
            size_advice=str(reasons_json.get("size_advice", "")),
        ),
        explanation_source=reasons_json.get("explanation_source", "fallback"),
        prompt_version=report.prompt_version,
        cache_hit=cache_hit,
        created_at=report.created_at,
    )


async def _write_report_cache(
    cache: FitReportCache,
    cache_key: str,
    response: FitReportResponse,
) -> None:
    payload = response.model_dump(mode="json")
    payload["cache_hit"] = False
    await cache.set(cache_key, payload, FIT_REPORT_CACHE_TTL_SECONDS)


def _parse_uuid(value: str, *, code: str, message: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except ValueError as exc:
        raise AppError(code=code, message=message, status_code=404) from exc


@router.post("/report", response_model=FitReportResponse)
async def create_or_get_fit_report(
    payload: FitReportRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    cache: Annotated[FitReportCache, Depends(get_fit_report_cache)],
    explainer: Annotated[FitExplanationService, Depends(get_fit_explanation_service)],
) -> FitReportResponse:
    product_uuid = _parse_uuid(
        payload.product_id,
        code="PRODUCT_NOT_FOUND",
        message="Ürün kaydı bulunamadı.",
    )
    product = (
        await session.execute(select(Product).where(Product.id == product_uuid))
    ).scalar_one_or_none()
    if product is None:
        raise AppError(
            code="PRODUCT_NOT_FOUND",
            message="Ürün kaydı bulunamadı.",
            status_code=404,
        )

    body_profile = (
        await session.execute(
            select(BodyProfile).where(BodyProfile.user_id == current_user.id)
        )
    ).scalar_one_or_none()
    if body_profile is None:
        raise AppError(
            code="MISSING_BODY_MEASUREMENTS",
            message="Beden uyumu raporu için lütfen önce vücut ölçülerinizi tamamlayın.",
            status_code=422,
            missing_fields=["height_cm", "chest_cm", "waist_cm", "hip_cm"],
        )

    profile_version = compute_profile_version(body_profile)
    cache_key = f"{current_user.id}:{profile_version}:{product.product_hash}"

    cached = await cache.get(cache_key)
    if cached is not None:
        cached["cache_hit"] = True
        await get_cost_telemetry_service().record_usage(
            provider="fit_llm",
            operation="fit_report_cache",
            cache_hit=True,
            explicit_cost_usd=0.0,
        )
        return FitReportResponse.model_validate(cached)

    existing_report = (
        await session.execute(
            select(FitReport).where(
                FitReport.user_id == current_user.id,
                FitReport.profile_version == profile_version,
                FitReport.product_hash == product.product_hash,
            )
        )
    ).scalar_one_or_none()
    if existing_report is not None:
        response = _report_to_response(existing_report, cache_hit=True)
        await _write_report_cache(cache, cache_key, response)
        return response

    parsed_product = _product_to_parsed_payload(product)
    measurements = _body_profile_to_dict(body_profile)
    shape_type: BodyShapeType = body_profile.body_shape_type  # type: ignore[assignment]

    fit_result = evaluate_fit(
        measurements,
        parsed_product,
        body_shape_type=shape_type,
        preferred_size_scheme=payload.preferred_size_scheme,
    )
    explanation, explanation_source, prompt_version = await explainer.generate(fit_result)

    region_fit_json = _build_region_fit_payload(fit_result)
    reasons_json = {
        "why_it_fits": explanation.why_it_fits,
        "watch_outs": explanation.watch_outs,
        "size_advice": explanation.size_advice,
        "explanation_source": explanation_source,
    }
    warnings_json = [
        {
            "code": w.code,
            "severity": w.severity,
            "message_tr": w.message_tr,
        }
        for w in fit_result.warnings
    ]

    report = FitReport(
        user_id=current_user.id,
        product_id=product.id,
        product_hash=product.product_hash,
        profile_version=profile_version,
        recommended_size=fit_result.recommended_size,
        alternative_size=fit_result.alternative_size,
        alternative_reason_code=fit_result.alternative_reason_code,
        is_estimated_chart=fit_result.is_estimated_chart,
        size_scheme=fit_result.size_scheme,
        score=fit_result.score,
        region_fit_json=region_fit_json,
        reasons_json=reasons_json,
        warnings_json=warnings_json,
        prompt_version=prompt_version,
    )
    session.add(report)
    await session.commit()
    await session.refresh(report)

    response = _report_to_response(report, cache_hit=False)
    await _write_report_cache(cache, cache_key, response)
    return response


@router.get("/reports/{report_id}", response_model=FitReportResponse)
async def get_fit_report(
    report_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> FitReportResponse:
    report_uuid = _parse_uuid(
        report_id,
        code="FIT_REPORT_NOT_FOUND",
        message="Beden uyum raporu bulunamadı.",
    )
    report = (
        await session.execute(
            select(FitReport).where(
                FitReport.id == report_uuid,
                FitReport.user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if report is None:
        raise AppError(
            code="FIT_REPORT_NOT_FOUND",
            message="Beden uyum raporu bulunamadı.",
            status_code=404,
        )
    return _report_to_response(report, cache_hit=True)


@router.post(
    "/reports/{report_id}/feedback",
    response_model=FitFeedbackResponse,
    status_code=status.HTTP_201_CREATED,
)
async def submit_fit_feedback(
    report_id: str,
    payload: FitFeedbackRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> FitFeedbackResponse:
    report_uuid = _parse_uuid(
        report_id,
        code="FIT_REPORT_NOT_FOUND",
        message="Beden uyum raporu bulunamadı.",
    )
    report = (
        await session.execute(
            select(FitReport).where(
                FitReport.id == report_uuid,
                FitReport.user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if report is None:
        raise AppError(
            code="FIT_REPORT_NOT_FOUND",
            message="Beden uyum raporu bulunamadı.",
            status_code=404,
        )

    cleaned_note = payload.region_note.strip() if payload.region_note else None
    feedback = FitFeedback(
        report_id=report.id,
        user_id=current_user.id,
        fit_feedback=payload.fit_feedback,
        region_note=cleaned_note or None,
    )
    session.add(feedback)
    await session.commit()
    await session.refresh(feedback)

    return FitFeedbackResponse(
        id=str(feedback.id),
        report_id=str(feedback.report_id),
        fit_feedback=feedback.fit_feedback,  # type: ignore[arg-type]
        region_note=feedback.region_note,
        created_at=feedback.created_at,
    )
