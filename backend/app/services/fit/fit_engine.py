"""F4-2, F4-3, F4-4: Pure deterministic fit & sizing rule engine.

Zero network, database, or LLM dependencies. Same (body_measurements, product)
inputs always produce identical recommended_size, score, deltas, and warnings.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

from app.schemas.product import FitType, ParsedProductPayload, StretchType
from app.services.fit.categories import (
    CATEGORY_MEASUREMENT_MATRIX,
    FIELD_TO_BODY_KEY,
    FIT_EASE_RANGES_CM,
    STRETCH_ALLOWANCE_CM,
    CanonicalCategory,
    ChartRegionField,
    GarmentSubType,
    PreferredSizeScheme,
    ResolvedSizeEntry,
    normalize_category,
    resolve_size_chart,
    size_sort_key,
    validate_required_measurements,
)
from app.services.fit.scoring import RegionPenalty, ScoreBreakdown, compute_score
from app.services.fit.warnings_engine import (
    FitWarning,
    HemClass,
    classify_hem,
    collect_warnings,
    projected_hem_ratio,
)
from app.services.shape import BodyShapeType, classify_body_shape

RegionFitLabel = Literal["tight", "ideal", "relaxed", "loose"]

# Asymmetric loss weights (F4-4): tight regions risk zipper/button failure.
TIGHT_LOSS_WEIGHT = 4.0
LOOSE_LOSS_WEIGHT = 1.0
RELAXED_LOSS_WEIGHT = 0.25

# Thresholds for classifying loose excess relative to ease_max + stretch.
RELAXED_EXCESS_BAND_CM = 4.0

# Between-sizes sensitivity: if runner-up loss is within this delta or fraction,
# report it as an alternative size with a technical reason code.
BETWEEN_SIZES_MAX_LOSS_DIFF = 12.0
BETWEEN_SIZES_MIN_RATIO = 0.25

# Per-region importance weights for asymmetric loss & measurement score.
REGION_WEIGHTS: dict[ChartRegionField, float] = {
    "chest": 1.0,
    "waist": 1.15,
    "hip": 1.1,
    "shoulder": 0.75,
    "inseam": 0.5,
}


@dataclass(frozen=True)
class RegionEvaluation:
    region: ChartRegionField
    body_cm: float
    garment_cm: float
    delta_cm: float
    label: RegionFitLabel
    tight_excess_cm: float
    loose_excess_cm: float
    weight: float


@dataclass(frozen=True)
class SizeEvaluation:
    size: str
    regions: tuple[RegionEvaluation, ...]
    loss: float
    score_breakdown: ScoreBreakdown
    garment_length_cm: float
    garment_inseam_cm: float | None


@dataclass(frozen=True)
class FitResult:
    canonical_category: CanonicalCategory
    sub_type: GarmentSubType
    body_shape_type: BodyShapeType
    recommended_size: str
    alternative_size: str | None
    alternative_reason_code: str | None
    score: int
    score_breakdown: ScoreBreakdown
    is_estimated_chart: bool
    size_scheme: str
    deltas_cm: dict[str, float]
    region_labels: dict[str, RegionFitLabel]
    warnings: tuple[FitWarning, ...]
    warning_codes: tuple[str, ...]
    hem_class: HemClass | None
    candidate_evaluations: tuple[SizeEvaluation, ...]


def _classify_region_delta(
    delta_cm: float,
    *,
    fit: FitType,
    stretch: StretchType,
) -> tuple[RegionFitLabel, float, float]:
    """F4-3: Classify region comfort delta into tight | ideal | relaxed | loose.

    Returns (label, tight_excess_cm, loose_excess_cm).
    - Effective lower bound is reduced by stretch allowance (stretchy fabric forgives tighter cut).
    - Effective upper bound is ease_max.
    """
    ease_min, ease_max = FIT_EASE_RANGES_CM[fit]
    stretch_allow = STRETCH_ALLOWANCE_CM[stretch]

    lower_bound = ease_min - stretch_allow
    upper_bound = ease_max

    if delta_cm < lower_bound:
        return "tight", round(lower_bound - delta_cm, 4), 0.0
    if delta_cm <= upper_bound:
        return "ideal", 0.0, 0.0
    excess = round(delta_cm - upper_bound, 4)
    if excess <= RELAXED_EXCESS_BAND_CM:
        return "relaxed", 0.0, excess
    return "loose", 0.0, excess


def _region_asymmetric_loss(evaluation: RegionEvaluation) -> float:
    """F4-4: Asymmetric loss punishing tight fit much more heavily than loose fit."""
    if evaluation.label == "tight":
        # Quadratic + linear penalty so severe tightness quickly dominates.
        excess = evaluation.tight_excess_cm
        return evaluation.weight * (TIGHT_LOSS_WEIGHT * excess + 0.5 * excess * excess)
    if evaluation.label == "relaxed":
        return evaluation.weight * RELAXED_LOSS_WEIGHT * evaluation.loose_excess_cm
    if evaluation.label == "loose":
        return evaluation.weight * LOOSE_LOSS_WEIGHT * evaluation.loose_excess_cm
    return 0.0


def _evaluate_candidate(
    entry: ResolvedSizeEntry,
    *,
    category: CanonicalCategory,
    sub_type: GarmentSubType,
    measurements: Mapping[str, float],
    body_shape: BodyShapeType,
    fit: FitType,
    stretch: StretchType,
    neckline: str | None,
    rise: str | None,
) -> SizeEvaluation:
    rule = CATEGORY_MEASUREMENT_MATRIX[category]
    region_evals: list[RegionEvaluation] = []
    penalties: list[RegionPenalty] = []

    check_fields: tuple[ChartRegionField, ...] = (
        rule.chart_primary_fields + rule.chart_optional_fields
    )
    for field in check_fields:
        garment_val = getattr(entry, field)
        body_key = FIELD_TO_BODY_KEY[field]
        body_val = measurements.get(body_key)
        if garment_val is None or body_val is None:
            continue
        delta_cm = round(garment_val - body_val, 4)
        label, tight_excess, loose_excess = _classify_region_delta(
            delta_cm,
            fit=fit,
            stretch=stretch,
        )
        weight = REGION_WEIGHTS[field]
        region_evals.append(
            RegionEvaluation(
                region=field,
                body_cm=body_val,
                garment_cm=garment_val,
                delta_cm=delta_cm,
                label=label,
                tight_excess_cm=tight_excess,
                loose_excess_cm=loose_excess,
                weight=weight,
            )
        )
        penalties.append(
            RegionPenalty(
                weight=weight,
                tight_excess_cm=tight_excess,
                loose_excess_cm=loose_excess,
            )
        )

    total_loss = sum(_region_asymmetric_loss(r) for r in region_evals)
    use_neckline = category in ("upper", "dress", "outerwear")
    use_rise = category == "lower"

    score_breakdown = compute_score(
        regions=penalties,
        body_shape=body_shape,
        fit=fit,
        neckline=neckline,
        rise=rise,
        use_neckline=use_neckline,
        use_rise=use_rise,
        sub_type=sub_type,
        height_cm=measurements["height_cm"],
        garment_length_cm=entry.length,
    )

    return SizeEvaluation(
        size=entry.size,
        regions=tuple(region_evals),
        loss=round(total_loss, 6),
        score_breakdown=score_breakdown,
        garment_length_cm=entry.length,
        garment_inseam_cm=entry.inseam,
    )


def _select_alternative_reason(
    best: SizeEvaluation,
    runner_up: SizeEvaluation,
) -> str:
    tight_regions = [r.region.upper() for r in best.regions if r.label == "tight"]
    loose_regions = [r.region.upper() for r in best.regions if r.label in ("relaxed", "loose")]

    if tight_regions and loose_regions:
        joined = "_".join(sorted(set(tight_regions + loose_regions))[:2])
        return f"BETWEEN_SIZES_{joined}"
    if tight_regions:
        joined = "_".join(sorted(set(tight_regions))[:2])
        return f"SIZE_UP_FOR_{joined}"
    if loose_regions:
        joined = "_".join(sorted(set(loose_regions))[:2])
        return f"SIZE_DOWN_FOR_{joined}"

    best_rank = size_sort_key(best.size)
    alt_rank = size_sort_key(runner_up.size)
    if alt_rank > best_rank:
        return "BETWEEN_SIZES_ROOMIER_FIT"
    return "BETWEEN_SIZES_CLOSER_FIT"


def _resolve_body_shape(
    validated_measurements: Mapping[str, float],
    explicit_shape: BodyShapeType | None,
) -> BodyShapeType:
    if explicit_shape is not None:
        return explicit_shape
    if (
        "chest_cm" in validated_measurements
        and "waist_cm" in validated_measurements
        and "hip_cm" in validated_measurements
    ):
        return classify_body_shape(
            chest_cm=validated_measurements["chest_cm"],
            waist_cm=validated_measurements["waist_cm"],
            hip_cm=validated_measurements["hip_cm"],
            shoulder_cm=validated_measurements.get("shoulder_cm"),
        )
    return "rectangle"


def evaluate_fit(
    body_measurements: Mapping[str, Any],
    product: ParsedProductPayload,
    *,
    body_shape_type: BodyShapeType | None = None,
    preferred_size_scheme: PreferredSizeScheme = "auto",
) -> FitResult:
    """Evaluate garment fit deterministically and return recommended size, score, and warnings."""
    category, sub_type = normalize_category(product.category, product.title)
    validated = validate_required_measurements(category, body_measurements)
    resolved_shape = _resolve_body_shape(validated, body_shape_type)

    fit: FitType = product.fit or "regular"
    stretch: StretchType = product.stretch or "none"

    resolved_chart = resolve_size_chart(
        product.size_chart,
        category=category,
        sub_type=sub_type,
        fit=fit,
        preferred_size_scheme=preferred_size_scheme,
    )

    candidates = [
        _evaluate_candidate(
            entry,
            category=category,
            sub_type=sub_type,
            measurements=validated,
            body_shape=resolved_shape,
            fit=fit,
            stretch=stretch,
            neckline=product.neckline,
            rise=product.rise,
        )
        for entry in resolved_chart.entries
    ]

    # Deterministic tie-breaking: lowest asymmetric loss -> highest score -> larger size (safety).
    ranked = sorted(
        candidates,
        key=lambda c: (c.loss, -c.score_breakdown.score, size_sort_key(c.size)),
    )
    best = ranked[0]

    alternative_size: str | None = None
    alternative_reason_code: str | None = None
    if len(ranked) > 1:
        runner_up = ranked[1]
        loss_diff = runner_up.loss - best.loss
        has_mixed_fit = any(r.label == "tight" for r in best.regions) or any(
            r.label in ("relaxed", "loose") for r in best.regions
        )
        if loss_diff <= BETWEEN_SIZES_MAX_LOSS_DIFF and (
            has_mixed_fit
            or best.loss == 0.0
            or loss_diff <= best.loss * BETWEEN_SIZES_MIN_RATIO
        ):
            alternative_size = runner_up.size
            alternative_reason_code = _select_alternative_reason(best, runner_up)

    hem_ratio = projected_hem_ratio(
        sub_type,
        height_cm=validated["height_cm"],
        garment_length_cm=best.garment_length_cm,
        body_inseam_cm=validated.get("inseam_cm"),
        garment_inseam_cm=best.garment_inseam_cm,
    )
    hem_class = classify_hem(hem_ratio) if hem_ratio is not None else None

    warnings = tuple(
        collect_warnings(
            fabric=product.fabric,
            stretch=stretch,
            title=product.title,
            hem_class=hem_class,
        )
    )

    deltas_cm = {r.region: r.delta_cm for r in best.regions}
    region_labels = {r.region: r.label for r in best.regions}

    return FitResult(
        canonical_category=category,
        sub_type=sub_type,
        body_shape_type=resolved_shape,
        recommended_size=best.size,
        alternative_size=alternative_size,
        alternative_reason_code=alternative_reason_code,
        score=best.score_breakdown.score,
        score_breakdown=best.score_breakdown,
        is_estimated_chart=resolved_chart.is_estimated_chart,
        size_scheme=resolved_chart.size_scheme,
        deltas_cm=deltas_cm,
        region_labels=region_labels,
        warnings=warnings,
        warning_codes=tuple(w.code for w in warnings),
        hem_class=hem_class,
        candidate_evaluations=tuple(ranked),
    )
