"""Measurement range bounds and body shape classification thresholds."""

# Canonical range bounds (stored in centimeters and kilograms)
HEIGHT_CM_MIN: float = 120.0
HEIGHT_CM_MAX: float = 230.0

WEIGHT_KG_MIN: float = 30.0
WEIGHT_KG_MAX: float = 250.0

CHEST_CM_MIN: float = 55.0
CHEST_CM_MAX: float = 180.0

WAIST_CM_MIN: float = 45.0
WAIST_CM_MAX: float = 170.0

HIP_CM_MIN: float = 55.0
HIP_CM_MAX: float = 190.0

SHOULDER_CM_MIN: float = 28.0
SHOULDER_CM_MAX: float = 75.0

INSEAM_CM_MIN: float = 50.0
INSEAM_CM_MAX: float = 120.0

# Biacromial shoulder width to upper-torso circumference equivalence factor
SHOULDER_CIRCUMFERENCE_FACTOR: float = 2.25

# Body shape ratio thresholds
APPLE_WAIST_TO_HIP_MIN: float = 0.90
APPLE_WAIST_TO_UPPER_MIN: float = 0.88

PEAR_HIP_DOMINANCE_MIN_RATIO: float = 0.06
INVERTED_TRIANGLE_UPPER_DOMINANCE_MIN_RATIO: float = 0.06

HOURGLASS_UPPER_HIP_MAX_DIFF_RATIO: float = 0.06
HOURGLASS_WAIST_TO_MIN_MAX: float = 0.78
