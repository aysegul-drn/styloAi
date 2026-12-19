"""F4-5: Documented deterministic fit score (0-100 integer). Pure module, no I/O, no LLM.

score = round(0.60 * measurement_fit + 0.25 * body_shape_fit + 0.15 * length_ratio_fit)

* measurement_fit (60%): weighted mean of per-region scores. Each region starts at 100 and loses
  `TIGHT_PENALTY_PER_CM` per cm below the ideal band (closure risk) and `LOOSE_PENALTY_PER_CM`
  per cm above it (asymmetric: tight is punished harder).
* body_shape_fit (25%): mean of lookup scores (fit silhouette, neckline, rise/waist height) for
  the user's `body_shape_type`. Unknown attributes are skipped; no attribute -> neutral score.
* length_ratio_fit (15%): garment length / height compared with an ideal ratio band per garment
  sub-type; `LENGTH_PENALTY_PER_0_01_RATIO` points lost per 0.01 ratio outside the band.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from app.schemas.product import FitType
from app.services.fit.categories import GarmentSubType
from app.services.shape import BodyShapeType

WEIGHT_MEASUREMENT = 0.60
WEIGHT_BODY_SHAPE = 0.25
WEIGHT_LENGTH = 0.15

TIGHT_PENALTY_PER_CM = 14.0
LOOSE_PENALTY_PER_CM = 5.0
LENGTH_PENALTY_PER_0_01_RATIO = 8.0
NEUTRAL_BODY_SHAPE_SCORE = 75.0

FIT_PREFERENCE: dict[BodyShapeType, dict[FitType, float]] = {
    "hourglass": {"slim": 95.0, "regular": 85.0, "oversize": 60.0},
    "pear": {"slim": 70.0, "regular": 90.0, "oversize": 80.0},
    "apple": {"slim": 55.0, "regular": 85.0, "oversize": 80.0},
    "rectangle": {"slim": 80.0, "regular": 85.0, "oversize": 90.0},
    "inverted_triangle": {"slim": 60.0, "regular": 85.0, "oversize": 75.0},
}

NECKLINE_PREFERENCE: dict[BodyShapeType, dict[str, float]] = {
    "hourglass": {"v": 95.0, "crew": 85.0, "polo": 80.0, "turtleneck": 75.0, "shirt": 85.0},
    "pear": {"v": 80.0, "crew": 90.0, "polo": 85.0, "turtleneck": 85.0, "shirt": 85.0},
    "apple": {"v": 95.0, "crew": 60.0, "polo": 65.0, "turtleneck": 55.0, "shirt": 80.0},
    "rectangle": {"v": 80.0, "crew": 90.0, "polo": 85.0, "turtleneck": 85.0, "shirt": 80.0},
    "inverted_triangle": {"v": 90.0, "crew": 55.0, "polo": 60.0, "turtleneck": 55.0, "shirt": 75.0},
}

RISE_PREFERENCE: dict[BodyShapeType, dict[str, float]] = {
    "hourglass": {"high": 95.0, "mid": 85.0, "low": 60.0},
    "pear": {"high": 90.0, "mid": 85.0, "low": 65.0},
    "apple": {"high": 65.0, "mid": 90.0, "low": 55.0},
    "rectangle": {"high": 90.0, "mid": 85.0, "low": 65.0},
    "inverted_triangle": {"high": 80.0, "mid": 85.0, "low": 85.0},
}

# Ideal garment_length / height_cm ratio bands per sub-type.
IDEAL_LENGTH_RATIO: dict[GarmentSubType, tuple[float, float]] = {
    "top": (0.34, 0.42),
    "outerwear": (0.38, 0.50),
    "trousers": (0.54, 0.64),
    "skirt": (0.28, 0.62),
    "shorts": (0.20, 0.30),
    "dress": (0.40, 0.75),
}


@dataclass(frozen=True)
class RegionPenalty:
    """Excess outside ideal band in cm (both >= 0); weight is region importance."""

    weight: float
    tight_excess_cm: float
    loose_excess_cm: float


@dataclass(frozen=True)
class ScoreBreakdown:
    score: int
    measurement_fit: float
    body_shape_fit: float
    length_ratio_fit: float


def classify_neckline(neckline: str | None) -> str | None:
    if not neckline:
        return None
    text = neckline.strip().lower()
    if text.startswith("v") and (len(text) == 1 or text[1] in " _-"):
        return "v"
    if "bisiklet" in text or "crew" in text or "round" in text:
        return "crew"
    if "polo" in text:
        return "polo"
    if "boğaz" in text or "bogaz" in text or "balık" in text or "turtle" in text:
        return "turtleneck"
    if "gömlek" in text or "gomlek" in text or "shirt" in text:
        return "shirt"
    return None


def classify_rise(rise: str | None) -> str | None:
    if not rise:
        return None
    text = rise.strip().lower()
    if "yüksek" in text or "yuksek" in text or "high" in text:
        return "high"
    if "düşük" in text or "dusuk" in text or "low" in text:
        return "low"
    if "orta" in text or "mid" in text or "regular" in text:
        return "mid"
    return None


def measurement_fit_score(regions: Sequence[RegionPenalty]) -> float:
    total_weight = sum(r.weight for r in regions)
    if total_weight <= 0:
        return 0.0
    weighted = 0.0
    for r in regions:
        region_score = (
            100.0
            - r.tight_excess_cm * TIGHT_PENALTY_PER_CM
            - r.loose_excess_cm * LOOSE_PENALTY_PER_CM
        )
        weighted += r.weight * max(0.0, min(100.0, region_score))
    return weighted / total_weight


def body_shape_fit_score(
    body_shape: BodyShapeType,
    *,
    fit: FitType,
    neckline: str | None,
    rise: str | None,
    use_neckline: bool,
    use_rise: bool,
) -> float:
    parts: list[float] = [FIT_PREFERENCE[body_shape][fit]]
    if use_neckline:
        neck_class = classify_neckline(neckline)
        if neck_class is not None:
            parts.append(NECKLINE_PREFERENCE[body_shape][neck_class])
    if use_rise:
        rise_class = classify_rise(rise)
        if rise_class is not None:
            parts.append(RISE_PREFERENCE[body_shape][rise_class])
    if not parts:
        return NEUTRAL_BODY_SHAPE_SCORE
    return sum(parts) / len(parts)


def length_ratio_fit_score(
    sub_type: GarmentSubType,
    *,
    height_cm: float,
    garment_length_cm: float,
) -> float:
    low, high = IDEAL_LENGTH_RATIO[sub_type]
    ratio = garment_length_cm / height_cm
    if ratio < low:
        deviation = low - ratio
    elif ratio > high:
        deviation = ratio - high
    else:
        deviation = 0.0
    return max(0.0, 100.0 - deviation * 100.0 * LENGTH_PENALTY_PER_0_01_RATIO)


def compute_score(
    *,
    regions: Sequence[RegionPenalty],
    body_shape: BodyShapeType,
    fit: FitType,
    neckline: str | None,
    rise: str | None,
    use_neckline: bool,
    use_rise: bool,
    sub_type: GarmentSubType,
    height_cm: float,
    garment_length_cm: float,
) -> ScoreBreakdown:
    measurement = measurement_fit_score(regions)
    shape = body_shape_fit_score(
        body_shape,
        fit=fit,
        neckline=neckline,
        rise=rise,
        use_neckline=use_neckline,
        use_rise=use_rise,
    )
    length = length_ratio_fit_score(
        sub_type,
        height_cm=height_cm,
        garment_length_cm=garment_length_cm,
    )
    raw = (
        WEIGHT_MEASUREMENT * measurement
        + WEIGHT_BODY_SHAPE * shape
        + WEIGHT_LENGTH * length
    )
    return ScoreBreakdown(
        score=max(0, min(100, int(round(raw)))),
        measurement_fit=measurement,
        body_shape_fit=shape,
        length_ratio_fit=length,
    )
