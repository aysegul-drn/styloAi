"""F4-1 & F4-7: Category measurement matrix, TR/EU fallback size charts, and validator.

Pure deterministic module with zero network, database, or LLM dependencies.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

from app.core.errors import AppError
from app.schemas.product import FitType, SizeChartEntry, StretchType

CanonicalCategory = Literal["upper", "lower", "dress", "outerwear"]
GarmentSubType = Literal["top", "trousers", "skirt", "shorts", "dress", "outerwear"]
SizeScheme = Literal["alpha", "numeric"]
PreferredSizeScheme = Literal["auto", "alpha", "numeric"]
BodyMeasurementKey = Literal[
    "chest_cm",
    "waist_cm",
    "hip_cm",
    "shoulder_cm",
    "inseam_cm",
    "height_cm",
]
ChartRegionField = Literal["chest", "waist", "hip", "shoulder", "inseam"]

# F4-3 documented comfort ease intervals (garment_cm - body_cm) per fit silhouette.
FIT_EASE_RANGES_CM: dict[FitType, tuple[float, float]] = {
    "slim": (-2.0, 1.0),
    "regular": (1.0, 5.0),
    "oversize": (6.0, 14.0),
}

# F4-3 documented fabric stretch allowances in centimeters.
STRETCH_ALLOWANCE_CM: dict[StretchType, float] = {
    "none": 0.0,
    "low": 2.0,
    "high": 5.0,
}

FIELD_TO_BODY_KEY: dict[ChartRegionField, BodyMeasurementKey] = {
    "chest": "chest_cm",
    "waist": "waist_cm",
    "hip": "hip_cm",
    "shoulder": "shoulder_cm",
    "inseam": "inseam_cm",
}

BODY_KEY_LABELS_TR: dict[BodyMeasurementKey, str] = {
    "height_cm": "Boy (height_cm)",
    "chest_cm": "Göğüs çevresi (chest_cm)",
    "waist_cm": "Bel çevresi (waist_cm)",
    "hip_cm": "Kalça çevresi (hip_cm)",
    "shoulder_cm": "Omuz genişliği (shoulder_cm)",
    "inseam_cm": "İç bacak boyu (inseam_cm)",
}


@dataclass(frozen=True)
class CategoryMeasurementRule:
    category: CanonicalCategory
    primary_measurements: tuple[BodyMeasurementKey, ...]
    secondary_measurements: tuple[BodyMeasurementKey, ...]
    required_body_measurements: tuple[BodyMeasurementKey, ...]
    chart_primary_fields: tuple[ChartRegionField, ...]
    chart_optional_fields: tuple[ChartRegionField, ...]


CATEGORY_MEASUREMENT_MATRIX: dict[CanonicalCategory, CategoryMeasurementRule] = {
    "upper": CategoryMeasurementRule(
        category="upper",
        primary_measurements=("chest_cm", "waist_cm"),
        secondary_measurements=("shoulder_cm", "height_cm"),
        required_body_measurements=("height_cm", "chest_cm", "waist_cm"),
        chart_primary_fields=("chest", "waist"),
        chart_optional_fields=("shoulder",),
    ),
    "lower": CategoryMeasurementRule(
        category="lower",
        primary_measurements=("waist_cm", "hip_cm"),
        secondary_measurements=("inseam_cm", "height_cm"),
        required_body_measurements=("height_cm", "waist_cm", "hip_cm"),
        chart_primary_fields=("waist", "hip"),
        chart_optional_fields=("inseam",),
    ),
    "dress": CategoryMeasurementRule(
        category="dress",
        primary_measurements=("chest_cm", "waist_cm", "hip_cm"),
        secondary_measurements=("shoulder_cm", "height_cm"),
        required_body_measurements=("height_cm", "chest_cm", "waist_cm", "hip_cm"),
        chart_primary_fields=("chest", "waist", "hip"),
        chart_optional_fields=("shoulder",),
    ),
    "outerwear": CategoryMeasurementRule(
        category="outerwear",
        primary_measurements=("chest_cm", "waist_cm"),
        secondary_measurements=("shoulder_cm", "hip_cm", "height_cm"),
        required_body_measurements=("height_cm", "chest_cm", "waist_cm"),
        chart_primary_fields=("chest", "waist"),
        chart_optional_fields=("shoulder", "hip"),
    ),
}

ALPHA_SIZES: tuple[str, ...] = ("XS", "S", "M", "L", "XL", "2XL", "3XL")
NUMERIC_SIZES: tuple[str, ...] = ("34", "36", "38", "40", "42", "44", "46", "48")

# Canonical TR/EU body standard baselines (EN 13402 / TR retail reference, in cm)
# indexed by numeric EU size 34..48.
_TR_EU_BASE_BODY_BY_NUMERIC: dict[str, dict[str, float]] = {
    "34": {"chest": 82.0, "waist": 64.0, "hip": 90.0, "shoulder": 37.0, "inseam": 77.0},
    "36": {"chest": 86.0, "waist": 68.0, "hip": 94.0, "shoulder": 38.5, "inseam": 77.5},
    "38": {"chest": 90.0, "waist": 72.0, "hip": 98.0, "shoulder": 40.0, "inseam": 78.0},
    "40": {"chest": 96.0, "waist": 78.0, "hip": 104.0, "shoulder": 41.5, "inseam": 78.5},
    "42": {"chest": 102.0, "waist": 84.0, "hip": 110.0, "shoulder": 43.0, "inseam": 79.0},
    "44": {"chest": 108.0, "waist": 90.0, "hip": 116.0, "shoulder": 44.5, "inseam": 79.0},
    "46": {"chest": 114.0, "waist": 96.0, "hip": 122.0, "shoulder": 46.0, "inseam": 79.5},
    "48": {"chest": 120.0, "waist": 102.0, "hip": 128.0, "shoulder": 47.5, "inseam": 79.5},
}

_STANDARD_LENGTH_BY_SUBTYPE: dict[GarmentSubType, dict[str, float]] = {
    "top": {
        "34": 60.0,
        "36": 62.0,
        "38": 64.0,
        "40": 66.0,
        "42": 68.0,
        "44": 70.0,
        "46": 72.0,
        "48": 73.0,
    },
    "outerwear": {
        "34": 66.0,
        "36": 68.0,
        "38": 70.0,
        "40": 72.0,
        "42": 74.0,
        "44": 76.0,
        "46": 78.0,
        "48": 79.0,
    },
    "trousers": {
        "34": 101.0,
        "36": 102.0,
        "38": 103.0,
        "40": 104.0,
        "42": 105.0,
        "44": 106.0,
        "46": 107.0,
        "48": 108.0,
    },
    "skirt": {
        "34": 62.0,
        "36": 63.0,
        "38": 64.0,
        "40": 65.0,
        "42": 66.0,
        "44": 67.0,
        "46": 68.0,
        "48": 69.0,
    },
    "shorts": {
        "34": 42.0,
        "36": 43.0,
        "38": 44.0,
        "40": 45.0,
        "42": 46.0,
        "44": 47.0,
        "46": 48.0,
        "48": 49.0,
    },
    "dress": {
        "34": 108.0,
        "36": 110.0,
        "38": 112.0,
        "40": 114.0,
        "42": 116.0,
        "44": 118.0,
        "46": 120.0,
        "48": 121.0,
    },
}

_ALPHA_TO_NUMERIC_KEY: dict[str, str] = {
    "XXS": "34",
    "XS": "34",
    "S": "36",
    "M": "38",
    "L": "40",
    "XL": "42",
    "XXL": "44",
    "2XL": "44",
    "XXXL": "46",
    "3XL": "46",
    "4XL": "48",
}

_SIZE_SORT_RANK: dict[str, int] = {
    "XXS": 0,
    "32": 0,
    "XS": 1,
    "34": 1,
    "S": 2,
    "36": 2,
    "M": 3,
    "38": 3,
    "L": 4,
    "40": 4,
    "XL": 5,
    "42": 5,
    "XXL": 6,
    "2XL": 6,
    "44": 6,
    "XXXL": 7,
    "3XL": 7,
    "46": 7,
    "4XL": 8,
    "48": 8,
}

_OUTERWEAR_KEYWORDS = (
    "outerwear",
    "dis_giyim",
    "dış giyim",
    "ceket",
    "blazer",
    "mont",
    "kaban",
    "trençkot",
    "trenckot",
    "trench",
    "parka",
    "hırka",
    "hirka",
    "pardösü",
    "pardosu",
    "coat",
    "jacket",
    "cardigan",
)
_DRESS_KEYWORDS = (
    "dress",
    "elbise",
    "tulum",
    "jumpsuit",
    "salopet",
    "abiye",
)
_SKIRT_KEYWORDS = ("etek", "skirt")
_SHORTS_KEYWORDS = ("şort", "sort", "shorts", "bermuda")
_TROUSERS_KEYWORDS = (
    "lower",
    "bottom",
    "alt",
    "pantolon",
    "jean",
    "denim",
    "trousers",
    "pants",
    "tayt",
    "legging",
    "jogger",
    "eşofman altı",
    "esofman alti",
)


class MissingBodyMeasurementsError(AppError):
    """F4-7 domain error raised when category-required body measurements are missing."""

    def __init__(self, missing_fields: list[str]) -> None:
        labels = ", ".join(
            BODY_KEY_LABELS_TR.get(field, field)  # type: ignore[arg-type]
            for field in missing_fields
        )
        super().__init__(
            code="MISSING_BODY_MEASUREMENTS",
            message=f"Bu ürün kategorisi için zorunlu vücut ölçüleri eksik: {labels}.",
            status_code=422,
            missing_fields=missing_fields,
        )


@dataclass(frozen=True)
class ResolvedSizeEntry:
    size: str
    chest: float | None
    waist: float | None
    hip: float | None
    shoulder: float | None
    inseam: float | None
    length: float


@dataclass(frozen=True)
class ResolvedSizeChart:
    entries: tuple[ResolvedSizeEntry, ...]
    is_estimated_chart: bool
    size_scheme: SizeScheme


def normalize_category(
    raw_category: str,
    title: str | None = None,
) -> tuple[CanonicalCategory, GarmentSubType]:
    """Map free-form Turkish/English product category into canonical F4-1 category + sub-type."""
    cat_text = (raw_category or "").strip().lower()
    combined = f"{cat_text} {(title or '').strip().lower()}".strip()

    if cat_text == "outerwear" or any(kw in cat_text for kw in _OUTERWEAR_KEYWORDS):
        return "outerwear", "outerwear"
    if cat_text == "dress" or any(kw in cat_text for kw in _DRESS_KEYWORDS):
        return "dress", "dress"
    if any(kw in cat_text for kw in _SKIRT_KEYWORDS):
        return "lower", "skirt"
    if any(kw in cat_text for kw in _SHORTS_KEYWORDS):
        return "lower", "shorts"
    if cat_text == "lower" or any(kw in cat_text for kw in _TROUSERS_KEYWORDS):
        if any(kw in combined for kw in _SKIRT_KEYWORDS):
            return "lower", "skirt"
        if any(kw in combined for kw in _SHORTS_KEYWORDS):
            return "lower", "shorts"
        return "lower", "trousers"
    if cat_text == "upper":
        return "upper", "top"

    # Secondary inspection including product title when category is generic (e.g. "giyim").
    if any(kw in combined for kw in _OUTERWEAR_KEYWORDS):
        return "outerwear", "outerwear"
    if any(kw in combined for kw in _DRESS_KEYWORDS):
        return "dress", "dress"
    if any(kw in combined for kw in _SKIRT_KEYWORDS):
        return "lower", "skirt"
    if any(kw in combined for kw in _SHORTS_KEYWORDS):
        return "lower", "shorts"
    if any(kw in combined for kw in _TROUSERS_KEYWORDS):
        return "lower", "trousers"
    return "upper", "top"


def validate_required_measurements(
    category: CanonicalCategory,
    measurements: Mapping[str, Any],
) -> dict[BodyMeasurementKey, float]:
    """F4-7: Validate presence of category-required body measurements without logging values."""
    rule = CATEGORY_MEASUREMENT_MATRIX[category]
    missing: list[str] = []
    validated: dict[BodyMeasurementKey, float] = {}

    all_keys: tuple[BodyMeasurementKey, ...] = (
        "height_cm",
        "chest_cm",
        "waist_cm",
        "hip_cm",
        "shoulder_cm",
        "inseam_cm",
    )
    for key in all_keys:
        raw_val = measurements.get(key)
        if raw_val is None:
            if key in rule.required_body_measurements:
                missing.append(key)
            continue
        try:
            num_val = float(raw_val)
        except (TypeError, ValueError):
            if key in rule.required_body_measurements:
                missing.append(key)
            continue
        if num_val <= 0.0:
            if key in rule.required_body_measurements:
                missing.append(key)
            continue
        validated[key] = num_val

    if missing:
        # Preserve canonical required field ordering deterministically.
        ordered_missing = [k for k in rule.required_body_measurements if k in missing]
        raise MissingBodyMeasurementsError(ordered_missing)

    return validated


def size_sort_key(size_label: str) -> tuple[int, float, str]:
    cleaned = size_label.strip().upper()
    if cleaned in _SIZE_SORT_RANK:
        return (0, float(_SIZE_SORT_RANK[cleaned]), cleaned)
    try:
        return (1, float(cleaned), cleaned)
    except ValueError:
        return (2, 0.0, cleaned)


def _map_size_to_standard_numeric(size_label: str) -> str:
    cleaned = size_label.strip().upper()
    if cleaned in _TR_EU_BASE_BODY_BY_NUMERIC:
        return cleaned
    if cleaned in _ALPHA_TO_NUMERIC_KEY:
        return _ALPHA_TO_NUMERIC_KEY[cleaned]
    # Handle numeric values outside exact even steps (e.g. jeans waist inches 26..36 or odd EU).
    try:
        val = float(cleaned)
    except ValueError:
        return "38"
    if 24.0 <= val <= 33.0:
        # Jeans waist-inch approximation to TR/EU 34..44.
        eu_equiv = 34.0 + (val - 26.0) * 1.25
    else:
        eu_equiv = val
    nearest = min(
        NUMERIC_SIZES,
        key=lambda candidate: abs(float(candidate) - eu_equiv),
    )
    return nearest


def _nominal_fit_ease_cm(fit: FitType) -> float:
    ease_min, ease_max = FIT_EASE_RANGES_CM[fit]
    return (ease_min + ease_max) / 2.0


def _build_standard_entry(
    size_label: str,
    *,
    category: CanonicalCategory,
    sub_type: GarmentSubType,
    fit: FitType,
) -> ResolvedSizeEntry:
    std_num = _map_size_to_standard_numeric(size_label)
    base = _TR_EU_BASE_BODY_BY_NUMERIC[std_num]
    nominal_ease = _nominal_fit_ease_cm(fit)
    rule = CATEGORY_MEASUREMENT_MATRIX[category]
    relevant_fields = set(rule.chart_primary_fields)

    chest = base["chest"] + nominal_ease if "chest" in relevant_fields else None
    waist = base["waist"] + nominal_ease if "waist" in relevant_fields else None
    hip = base["hip"] + nominal_ease if "hip" in relevant_fields else None
    length = _STANDARD_LENGTH_BY_SUBTYPE[sub_type][std_num]
    inseam = base["inseam"] if sub_type == "trousers" else None

    return ResolvedSizeEntry(
        size=size_label,
        chest=chest,
        waist=waist,
        hip=hip,
        shoulder=None,
        inseam=inseam,
        length=length,
    )


def _detect_scheme_from_keys(keys: list[str], default_scheme: SizeScheme) -> SizeScheme:
    numeric_count = 0
    alpha_count = 0
    for key in keys:
        cleaned = key.strip().upper()
        if cleaned in NUMERIC_SIZES or cleaned.isdigit():
            numeric_count += 1
        elif cleaned in _ALPHA_TO_NUMERIC_KEY:
            alpha_count += 1
    if numeric_count > alpha_count:
        return "numeric"
    if alpha_count > 0:
        return "alpha"
    return default_scheme


def resolve_size_chart(
    size_chart: Mapping[str, SizeChartEntry | Mapping[str, Any]] | None,
    *,
    category: CanonicalCategory,
    sub_type: GarmentSubType,
    fit: FitType,
    preferred_size_scheme: PreferredSizeScheme = "auto",
) -> ResolvedSizeChart:
    """F4-1: Resolve product size chart or fall back to TR/EU standards (`is_estimated_chart`)."""
    if preferred_size_scheme == "auto":
        default_scheme: SizeScheme = "numeric" if category == "lower" else "alpha"
    else:
        default_scheme = preferred_size_scheme

    if not size_chart:
        target_sizes = NUMERIC_SIZES if default_scheme == "numeric" else ALPHA_SIZES
        entries = tuple(
            _build_standard_entry(
                size_label,
                category=category,
                sub_type=sub_type,
                fit=fit,
            )
            for size_label in target_sizes
        )
        return ResolvedSizeChart(
            entries=entries,
            is_estimated_chart=True,
            size_scheme=default_scheme,
        )

    rule = CATEGORY_MEASUREMENT_MATRIX[category]
    sorted_keys = sorted(size_chart.keys(), key=size_sort_key)
    scheme = _detect_scheme_from_keys(sorted_keys, default_scheme)

    is_estimated = False
    resolved_entries: list[ResolvedSizeEntry] = []

    for raw_key in sorted_keys:
        raw_entry = size_chart[raw_key]
        entry = (
            raw_entry
            if isinstance(raw_entry, SizeChartEntry)
            else SizeChartEntry.model_validate(raw_entry)
        )
        fallback = _build_standard_entry(
            raw_key.strip(),
            category=category,
            sub_type=sub_type,
            fit=fit,
        )

        field_values: dict[str, float | None] = {
            "chest": entry.chest,
            "waist": entry.waist,
            "hip": entry.hip,
            "shoulder": entry.shoulder,
            "inseam": entry.inseam,
        }

        for primary_field in rule.chart_primary_fields:
            if field_values[primary_field] is None:
                field_values[primary_field] = getattr(fallback, primary_field)
                is_estimated = True

        length_val = entry.length if entry.length is not None else fallback.length

        resolved_entries.append(
            ResolvedSizeEntry(
                size=raw_key.strip(),
                chest=field_values["chest"],
                waist=field_values["waist"],
                hip=field_values["hip"],
                shoulder=field_values["shoulder"],
                inseam=field_values["inseam"],
                length=length_val,
            )
        )

    return ResolvedSizeChart(
        entries=tuple(resolved_entries),
        is_estimated_chart=is_estimated,
        size_scheme=scheme,
    )
