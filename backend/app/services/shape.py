"""Pure deterministic body shape classifier (zero I/O, zero framework dependencies)."""

from typing import Literal

from app.services.shape_thresholds import (
    APPLE_WAIST_TO_HIP_MIN,
    APPLE_WAIST_TO_UPPER_MIN,
    HOURGLASS_UPPER_HIP_MAX_DIFF_RATIO,
    HOURGLASS_WAIST_TO_MIN_MAX,
    INVERTED_TRIANGLE_UPPER_DOMINANCE_MIN_RATIO,
    PEAR_HIP_DOMINANCE_MIN_RATIO,
    SHOULDER_CIRCUMFERENCE_FACTOR,
)

BodyShapeType = Literal[
    "hourglass",
    "pear",
    "apple",
    "rectangle",
    "inverted_triangle",
]

BODY_SHAPE_LABELS_TR: dict[BodyShapeType, str] = {
    "hourglass": "Kum Saati",
    "pear": "Armut",
    "apple": "Elma",
    "rectangle": "Dikdörtgen",
    "inverted_triangle": "Ters Üçgen",
}


def classify_body_shape(
    *,
    chest_cm: float,
    waist_cm: float,
    hip_cm: float,
    shoulder_cm: float | None = None,
) -> BodyShapeType:
    """Classify body shape deterministically from canonical centimeter measurements."""
    if chest_cm <= 0 or waist_cm <= 0 or hip_cm <= 0:
        raise ValueError("Chest, waist, and hip measurements must be positive.")
    if shoulder_cm is not None and shoulder_cm <= 0:
        raise ValueError("Shoulder measurement must be positive when provided.")

    upper_cm = (
        max(chest_cm, shoulder_cm * SHOULDER_CIRCUMFERENCE_FACTOR)
        if shoulder_cm is not None
        else chest_cm
    )

    waist_to_hip = waist_cm / hip_cm
    waist_to_upper = waist_cm / upper_cm

    # 1. Apple: prominent midsection relative to both hips and upper torso
    if waist_to_hip >= APPLE_WAIST_TO_HIP_MIN and waist_to_upper >= APPLE_WAIST_TO_UPPER_MIN:
        return "apple"

    # 2. Pear: hips noticeably wider than upper torso
    if (hip_cm - upper_cm) / upper_cm >= PEAR_HIP_DOMINANCE_MIN_RATIO:
        return "pear"

    # 3. Inverted Triangle: upper torso / shoulders noticeably wider than hips
    if (upper_cm - hip_cm) / hip_cm >= INVERTED_TRIANGLE_UPPER_DOMINANCE_MIN_RATIO:
        return "inverted_triangle"

    # 4. Hourglass: balanced upper torso and hips with well-defined waist
    upper_hip_diff_ratio = abs(upper_cm - hip_cm) / max(upper_cm, hip_cm)
    waist_to_min_curve = waist_cm / min(upper_cm, hip_cm)
    if (
        upper_hip_diff_ratio <= HOURGLASS_UPPER_HIP_MAX_DIFF_RATIO
        and waist_to_min_curve <= HOURGLASS_WAIST_TO_MIN_MAX
    ):
        return "hourglass"

    # 5. Rectangle: balanced proportions with moderate waist definition
    return "rectangle"


def get_body_shape_label_tr(shape: BodyShapeType) -> str:
    return BODY_SHAPE_LABELS_TR[shape]
