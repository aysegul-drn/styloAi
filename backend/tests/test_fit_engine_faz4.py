import time
from typing import Any

import pytest

from app.schemas.product import FabricComponent, ParsedProductPayload, SizeChartEntry
from app.services.fit.categories import (
    MissingBodyMeasurementsError,
    normalize_category,
    resolve_size_chart,
    validate_required_measurements,
)
from app.services.fit.fit_engine import _classify_region_delta, evaluate_fit
from app.services.fit.scoring import (
    WEIGHT_BODY_SHAPE,
    WEIGHT_LENGTH,
    WEIGHT_MEASUREMENT,
)
from app.services.shape import BodyShapeType

BODY_BY_SHAPE: dict[BodyShapeType, dict[str, float]] = {
    "hourglass": {
        "height_cm": 168.0,
        "chest_cm": 92.0,
        "waist_cm": 68.0,
        "hip_cm": 94.0,
        "shoulder_cm": 39.0,
        "inseam_cm": 78.0,
    },
    "pear": {
        "height_cm": 165.0,
        "chest_cm": 84.0,
        "waist_cm": 68.0,
        "hip_cm": 102.0,
        "shoulder_cm": 37.5,
        "inseam_cm": 76.0,
    },
    "apple": {
        "height_cm": 164.0,
        "chest_cm": 98.0,
        "waist_cm": 90.0,
        "hip_cm": 98.0,
        "shoulder_cm": 40.0,
        "inseam_cm": 75.0,
    },
    "rectangle": {
        "height_cm": 170.0,
        "chest_cm": 88.0,
        "waist_cm": 76.0,
        "hip_cm": 92.0,
        "shoulder_cm": 39.5,
        "inseam_cm": 79.0,
    },
    "inverted_triangle": {
        "height_cm": 172.0,
        "chest_cm": 100.0,
        "waist_cm": 76.0,
        "hip_cm": 88.0,
        "shoulder_cm": 44.0,
        "inseam_cm": 80.0,
    },
}


def _make_product(
    *,
    title: str = "Standart Ürün",
    category: str = "gomlek",
    fit: str | None = "regular",
    stretch: str | None = "none",
    neckline: str | None = "v_yaka",
    rise: str | None = None,
    fabric: list[dict[str, Any]] | None = None,
    size_chart: dict[str, dict[str, float]] | None = None,
) -> ParsedProductPayload:
    return ParsedProductPayload(
        title=title,
        category=category,
        fit=fit,  # type: ignore[arg-type]
        stretch=stretch,  # type: ignore[arg-type]
        neckline=neckline,
        rise=rise,
        fabric=[FabricComponent.model_validate(f) for f in (fabric or [])],
        size_chart={k: SizeChartEntry.model_validate(v) for k, v in (size_chart or {}).items()},
        confidence=0.95,
    )


def test_score_weights_sum_to_one() -> None:
    assert abs((WEIGHT_MEASUREMENT + WEIGHT_BODY_SHAPE + WEIGHT_LENGTH) - 1.0) < 1e-9


# 15 parametric scenarios: 5 body shapes x 3 fits (slim, regular, oversize)
@pytest.mark.parametrize("shape", list(BODY_BY_SHAPE.keys()))
@pytest.mark.parametrize("fit", ["slim", "regular", "oversize"])
def test_five_body_shapes_by_three_fits_estimated_chart_deterministic(
    shape: BodyShapeType,
    fit: str,
) -> None:
    body = BODY_BY_SHAPE[shape]
    product = _make_product(
        title=f"Test Gömlek {fit}",
        category="gomlek",
        fit=fit,
        stretch="none",
        neckline="v_yaka",
        size_chart=None,
    )

    first = evaluate_fit(body, product, body_shape_type=shape)
    second = evaluate_fit(body, product, body_shape_type=shape)

    assert first.is_estimated_chart is True
    assert first.canonical_category == "upper"
    assert first.size_scheme == "alpha"
    assert first.recommended_size in ("XS", "S", "M", "L", "XL", "2XL", "3XL")
    assert 0 <= first.score <= 100
    assert first.recommended_size == second.recommended_size
    assert first.score == second.score
    assert first.warning_codes == second.warning_codes
    assert first.deltas_cm == second.deltas_cm


# Boundary scenarios for _classify_region_delta (F4-3)
@pytest.mark.parametrize(
    ("delta_cm", "fit", "stretch", "expected_label"),
    [
        (-2.0, "slim", "none", "ideal"),
        (-2.1, "slim", "none", "tight"),
        (1.0, "slim", "none", "ideal"),
        (1.5, "slim", "none", "relaxed"),
        (5.5, "slim", "none", "loose"),
        (1.0, "regular", "none", "ideal"),
        (5.0, "regular", "none", "ideal"),
        (0.5, "regular", "none", "tight"),
        (-1.0, "regular", "low", "ideal"),
        (-4.0, "regular", "high", "ideal"),
        (-4.1, "regular", "high", "tight"),
        (6.0, "oversize", "none", "ideal"),
        (14.0, "oversize", "none", "ideal"),
        (18.0, "oversize", "none", "relaxed"),
        (18.1, "oversize", "none", "loose"),
    ],
)
def test_region_delta_classification_boundaries(
    delta_cm: float,
    fit: str,
    stretch: str,
    expected_label: str,
) -> None:
    label, tight_excess, loose_excess = _classify_region_delta(
        delta_cm,
        fit=fit,  # type: ignore[arg-type]
        stretch=stretch,  # type: ignore[arg-type]
    )
    assert label == expected_label
    if label == "tight":
        assert tight_excess > 0.0
        assert loose_excess == 0.0
    elif label == "ideal":
        assert tight_excess == 0.0
        assert loose_excess == 0.0
    else:
        assert tight_excess == 0.0
        assert loose_excess > 0.0


def test_asymmetric_loss_prefers_larger_size_when_tight_risk_exists() -> None:
    body = {"height_cm": 170.0, "chest_cm": 92.0, "waist_cm": 74.0, "hip_cm": 96.0}
    product = _make_product(
        title="Dokuma Gömlek",
        category="gomlek",
        fit="regular",
        stretch="none",
        size_chart={
            "S": {"chest": 90.0, "waist": 72.0, "length": 64.0},   # tight: -2cm
            "M": {"chest": 96.0, "waist": 78.0, "length": 66.0},   # ideal: +4cm
        },
    )
    result = evaluate_fit(body, product, body_shape_type="rectangle")
    assert result.recommended_size == "M"
    assert result.is_estimated_chart is False


def test_high_stretch_allows_snugger_size_than_non_stretch() -> None:
    body = {"height_cm": 168.0, "chest_cm": 92.0, "waist_cm": 70.0, "hip_cm": 95.0}
    chart = {
        "S": {"chest": 89.0, "waist": 67.0, "length": 62.0},  # delta -3
        "M": {"chest": 95.0, "waist": 73.0, "length": 64.0},  # delta +3
    }
    rigid = evaluate_fit(
        body,
        _make_product(category="tisort", fit="regular", stretch="none", size_chart=chart),
        body_shape_type="hourglass",
    )
    stretchy = evaluate_fit(
        body,
        _make_product(category="tisort", fit="regular", stretch="high", size_chart=chart),
        body_shape_type="hourglass",
    )
    assert rigid.recommended_size == "M"
    assert stretchy.recommended_size == "S"


def test_between_sizes_returns_alternative_and_reason_code() -> None:
    body = {"height_cm": 168.0, "chest_cm": 94.0, "waist_cm": 74.0, "hip_cm": 106.0}
    product = _make_product(
        title="Kalem Elbise",
        category="elbise",
        fit="regular",
        stretch="none",
        size_chart={
            "S": {"chest": 93.0, "waist": 75.0, "hip": 98.0, "length": 105.0},
            "M": {"chest": 97.0, "waist": 78.0, "hip": 106.0, "length": 107.0},
            "L": {"chest": 102.0, "waist": 83.0, "hip": 112.0, "length": 109.0},
        },
    )
    result = evaluate_fit(body, product, body_shape_type="pear")
    assert result.recommended_size in ("M", "L")
    assert result.alternative_size is not None
    assert result.alternative_reason_code is not None
    assert result.alternative_reason_code.startswith(("BETWEEN_SIZES_", "SIZE_"))


def test_partial_size_chart_falls_back_and_sets_estimated_flag() -> None:
    resolved = resolve_size_chart(
        {"38": {"waist": 74.0}},  # hip missing for lower category
        category="lower",
        sub_type="trousers",
        fit="regular",
    )
    assert resolved.is_estimated_chart is True
    assert resolved.size_scheme == "numeric"
    assert resolved.entries[0].size == "38"
    assert resolved.entries[0].waist == 74.0
    assert resolved.entries[0].hip is not None


@pytest.mark.parametrize(
    ("raw_category", "expected_cat", "expected_sub"),
    [
        ("gomlek", "upper", "top"),
        ("pantolon", "lower", "trousers"),
        ("etek", "lower", "skirt"),
        ("şort", "lower", "shorts"),
        ("elbise", "dress", "dress"),
        ("trençkot", "outerwear", "outerwear"),
    ],
)
def test_category_normalization(raw_category: str, expected_cat: str, expected_sub: str) -> None:
    cat, sub = normalize_category(raw_category)
    assert cat == expected_cat
    assert sub == expected_sub


def test_missing_body_measurements_raises_standard_error() -> None:
    with pytest.raises(MissingBodyMeasurementsError) as exc_info:
        validate_required_measurements(
            "lower",
            {"height_cm": 168.0, "waist_cm": 70.0},
        )
    err = exc_info.value
    assert err.code == "MISSING_BODY_MEASUREMENTS"
    assert err.status_code == 422
    assert err.missing_fields == ["hip_cm"]


def test_warning_synthetic_heat_and_sheer_and_shrinkage() -> None:
    body = BODY_BY_SHAPE["hourglass"]
    synthetic_product = _make_product(
        title="Beyaz Şifon Bluz",
        category="gomlek",
        fabric=[{"name": "Polyester", "pct": 75.0}, {"name": "Elastan", "pct": 25.0}],
        stretch="low",
    )
    syn_res = evaluate_fit(body, synthetic_product, body_shape_type="hourglass")
    assert "SYNTHETIC_HEAT_RISK" in syn_res.warning_codes
    assert "SHEER_UNDERWEAR_RISK" in syn_res.warning_codes

    cotton_product = _make_product(
        title="Beyaz Pamuklu Gömlek",
        category="gomlek",
        fabric=[{"name": "Pamuk", "pct": 100.0}],
        stretch="none",
    )
    cot_res = evaluate_fit(body, cotton_product, body_shape_type="hourglass")
    assert "NATURAL_FIBER_SHRINKAGE" in cot_res.warning_codes
    assert "SHEER_UNDERWEAR_RISK" in cot_res.warning_codes


@pytest.mark.parametrize(
    ("category", "height_cm", "length_cm", "expected_hem_code"),
    [
        ("elbise", 170.0, 82.0, "HEM_ABOVE_KNEE"),
        ("elbise", 170.0, 108.0, "HEM_MIDI"),
        ("elbise", 170.0, 130.0, "HEM_ANKLE"),
        ("elbise", 160.0, 140.0, "HEM_FLOOR_DRAG"),
    ],
)
def test_hem_length_projection_warnings(
    category: str,
    height_cm: float,
    length_cm: float,
    expected_hem_code: str,
) -> None:
    body = {
        "height_cm": height_cm,
        "chest_cm": 90.0,
        "waist_cm": 72.0,
        "hip_cm": 98.0,
    }
    product = _make_product(
        title="Elbise",
        category=category,
        size_chart={"M": {"chest": 92.0, "waist": 74.0, "hip": 100.0, "length": length_cm}},
    )
    result = evaluate_fit(body, product, body_shape_type="hourglass")
    assert expected_hem_code in result.warning_codes


def test_single_fit_evaluation_under_5ms_cpu() -> None:
    body = BODY_BY_SHAPE["pear"]
    product = _make_product(
        title="Yüksek Bel Pantolon",
        category="pantolon",
        fit="regular",
        rise="yuksek_bel",
        stretch="low",
        fabric=[{"name": "Pamuk", "pct": 98.0}, {"name": "Elastan", "pct": 2.0}],
    )
    # Warm-up
    evaluate_fit(body, product, body_shape_type="pear")

    iterations = 100
    start = time.perf_counter()
    for _ in range(iterations):
        evaluate_fit(body, product, body_shape_type="pear")
    avg_ms = (time.perf_counter() - start) * 1000.0 / iterations
    assert avg_ms < 5.0
