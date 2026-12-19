"""F4-6: Deterministic fabric / season / height-length warning rules. Pure module."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from app.schemas.product import FabricComponent, StretchType
from app.services.fit.categories import GarmentSubType

HemClass = Literal["above_knee", "midi", "ankle", "floor"]

SYNTHETIC_SHARE_THRESHOLD_PCT = 70.0
NATURAL_SHRINK_SHARE_PCT = 99.5

# Anthropometric ratios (fraction of standing height), documented constants.
SKIRT_TROUSER_WAIST_HEIGHT_RATIO = 0.60
DRESS_SHOULDER_HEIGHT_RATIO = 0.82
HEM_ABOVE_KNEE_RATIO = 0.285  # hem higher than knee line (knee ~0.285 * height from floor)
HEM_MIDI_RATIO = 0.12
HEM_FLOOR_RATIO = 0.0  # hem at/below floor level

SYNTHETIC_FIBERS = frozenset({"polyester", "akrilik", "naylon", "poliamid", "polyamide"})
SHRINK_PRONE_FIBERS = frozenset({"pamuk", "keten", "viskon"})

_SHEER_KEYWORDS = (
    "ince",
    "şifon",
    "sifon",
    "chiffon",
    "tül",
    "tul",
    "transparan",
    "sheer",
    "voile",
    "dantel",
)
_LIGHT_COLOR_KEYWORDS = (
    "beyaz",
    "white",
    "krem",
    "cream",
    "ekru",
    "ecru",
    "bej",
    "beige",
    "açık",
    "acik",
    "pastel",
    "ivory",
)

WARNING_MESSAGES_TR: dict[str, str] = {
    "SYNTHETIC_HEAT_RISK": "Yüksek sentetik oranı sıcak havada terletebilir.",
    "SHEER_UNDERWEAR_RISK": "İnce/açık renk dokuma kumaş iç çamaşırını gösterebilir.",
    "NATURAL_FIBER_SHRINKAGE": "Esnemeyen doğal lif yıkamada çekebilir; bir beden büyük düşünün.",
    "HEM_ABOVE_KNEE": "Bu boyunuzla ürünün bitişi diz üstü kalır.",
    "HEM_MIDI": "Bu boyunuzla ürünün bitişi midi (diz altı) boyda kalır.",
    "HEM_ANKLE": "Bu boyunuzla ürünün bitişi bilek hizasında kalır.",
    "HEM_FLOOR_DRAG": "Bu boyunuzla ürün yere değer; paça/etek kısaltma gerekebilir.",
}
WARNING_SEVERITY: dict[str, Literal["info", "warning"]] = {
    "SYNTHETIC_HEAT_RISK": "warning",
    "SHEER_UNDERWEAR_RISK": "warning",
    "NATURAL_FIBER_SHRINKAGE": "warning",
    "HEM_ABOVE_KNEE": "info",
    "HEM_MIDI": "info",
    "HEM_ANKLE": "info",
    "HEM_FLOOR_DRAG": "warning",
}
HEM_CLASS_TO_CODE: dict[HemClass, str] = {
    "above_knee": "HEM_ABOVE_KNEE",
    "midi": "HEM_MIDI",
    "ankle": "HEM_ANKLE",
    "floor": "HEM_FLOOR_DRAG",
}


@dataclass(frozen=True)
class FitWarning:
    code: str
    message_tr: str
    severity: Literal["info", "warning"]


def _make(code: str) -> FitWarning:
    return FitWarning(code, WARNING_MESSAGES_TR[code], WARNING_SEVERITY[code])


def _fiber_key(name: str) -> str:
    return name.strip().lower()


def synthetic_share_pct(fabric: Sequence[FabricComponent]) -> float:
    return sum(c.pct or 0.0 for c in fabric if _fiber_key(c.name) in SYNTHETIC_FIBERS)


def is_shrink_prone_pure_natural(fabric: Sequence[FabricComponent]) -> bool:
    if not fabric:
        return False
    if len(fabric) == 1 and fabric[0].pct is None:
        return _fiber_key(fabric[0].name) in SHRINK_PRONE_FIBERS
    share = sum(c.pct or 0.0 for c in fabric if _fiber_key(c.name) in SHRINK_PRONE_FIBERS)
    return share >= NATURAL_SHRINK_SHARE_PCT


def projected_hem_ratio(
    sub_type: GarmentSubType,
    *,
    height_cm: float,
    garment_length_cm: float,
    body_inseam_cm: float | None = None,
    garment_inseam_cm: float | None = None,
) -> float | None:
    """Hem height above floor as a fraction of height (None for tops/outerwear)."""
    if sub_type in ("top", "outerwear"):
        return None
    if (
        sub_type == "trousers"
        and body_inseam_cm is not None
        and garment_inseam_cm is not None
    ):
        hem_cm = body_inseam_cm - garment_inseam_cm
    elif sub_type == "dress":
        hem_cm = height_cm * DRESS_SHOULDER_HEIGHT_RATIO - garment_length_cm
    else:
        hem_cm = height_cm * SKIRT_TROUSER_WAIST_HEIGHT_RATIO - garment_length_cm
    return hem_cm / height_cm


def classify_hem(ratio: float) -> HemClass:
    if ratio > HEM_ABOVE_KNEE_RATIO:
        return "above_knee"
    if ratio > HEM_MIDI_RATIO:
        return "midi"
    if ratio > HEM_FLOOR_RATIO:
        return "ankle"
    return "floor"


def collect_warnings(
    *,
    fabric: Sequence[FabricComponent],
    stretch: StretchType,
    title: str,
    hem_class: HemClass | None,
) -> list[FitWarning]:
    """Return warnings in a fixed rule order so output is fully deterministic."""
    result: list[FitWarning] = []

    if synthetic_share_pct(fabric) >= SYNTHETIC_SHARE_THRESHOLD_PCT:
        result.append(_make("SYNTHETIC_HEAT_RISK"))

    text = title.lower()
    has_sheer_word = any(k in text for k in _SHEER_KEYWORDS)
    has_light_color = any(k in text for k in _LIGHT_COLOR_KEYWORDS)
    natural_woven = stretch == "none" and any(
        _fiber_key(c.name) in SHRINK_PRONE_FIBERS | {"ipek"} for c in fabric
    )
    if has_sheer_word or (has_light_color and natural_woven):
        result.append(_make("SHEER_UNDERWEAR_RISK"))

    if stretch == "none" and is_shrink_prone_pure_natural(fabric):
        result.append(_make("NATURAL_FIBER_SHRINKAGE"))

    if hem_class is not None:
        result.append(_make(HEM_CLASS_TO_CODE[hem_class]))
    return result
