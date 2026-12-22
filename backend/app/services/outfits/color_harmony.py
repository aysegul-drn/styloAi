"""F9-2: Deterministic HSL color harmony engine with Turkish capsule neutral palette."""

from dataclasses import dataclass

from app.schemas.outfit import HarmonyType, OutfitOccasion, OutfitSlot

# Turkish/English color keyword -> (canonical_turkish_name, hex_rgb)
KNOWN_COLORS: dict[str, tuple[str, str]] = {
    "siyah": ("siyah", "#1E1E20"),
    "black": ("siyah", "#1E1E20"),
    "beyaz": ("beyaz", "#F8F8F6"),
    "white": ("beyaz", "#F8F8F6"),
    "ekru": ("ekru", "#F3EDE2"),
    "ecru": ("ekru", "#F3EDE2"),
    "krem": ("ekru", "#F3EDE2"),
    "cream": ("ekru", "#F3EDE2"),
    "lacivert": ("lacivert", "#1F2F4E"),
    "navy": ("lacivert", "#1F2F4E"),
    "vizon": ("vizon", "#9A8978"),
    "taupe": ("vizon", "#9A8978"),
    "toprak": ("toprak", "#8C5A3C"),
    "kahve": ("kahve", "#6E4732"),
    "kahverengi": ("kahve", "#6E4732"),
    "brown": ("kahve", "#6E4732"),
    "taba": ("taba", "#A66A3E"),
    "camel": ("taba", "#A66A3E"),
    "bej": ("bej", "#D8C7AE"),
    "beige": ("bej", "#D8C7AE"),
    "gri": ("gri", "#80848A"),
    "grey": ("gri", "#80848A"),
    "gray": ("gri", "#80848A"),
    "antrasit": ("antrasit", "#3A3E44"),
    "kırmızı": ("kırmızı", "#A83232"),
    "kirmizi": ("kırmızı", "#A83232"),
    "red": ("kırmızı", "#A83232"),
    "bordo": ("bordo", "#6E2332"),
    "burgundy": ("bordo", "#6E2332"),
    "mavi": ("mavi", "#3B6FA0"),
    "blue": ("mavi", "#3B6FA0"),
    "bebe mavi": ("açık mavi", "#9DC2E5"),
    "açık mavi": ("açık mavi", "#9DC2E5"),
    "yeşil": ("yeşil", "#3D6B4F"),
    "yesil": ("yeşil", "#3D6B4F"),
    "green": ("yeşil", "#3D6B4F"),
    "haki": ("haki", "#5D6547"),
    "khaki": ("haki", "#5D6547"),
    "zümrüt": ("zümrüt", "#1F6F54"),
    "pembe": ("pembe", "#D48A9A"),
    "pink": ("pembe", "#D48A9A"),
    "pudra": ("pudra", "#E5C4C9"),
    "sarı": ("sarı", "#D4A838"),
    "sari": ("sarı", "#D4A838"),
    "yellow": ("sarı", "#D4A838"),
    "hardal": ("hardal", "#C4912A"),
    "turuncu": ("turuncu", "#D16A33"),
    "orange": ("turuncu", "#D16A33"),
    "mor": ("mor", "#6B4C7E"),
    "purple": ("mor", "#6B4C7E"),
    "lila": ("lila", "#B49AC9"),
    "indigo": ("lacivert", "#1F2F4E"),
    "denim": ("mavi", "#3B6FA0"),
}

CAPSULE_NEUTRALS: dict[str, str] = {
    "ekru": "#F3EDE2",
    "siyah": "#1E1E20",
    "lacivert": "#1F2F4E",
    "vizon": "#9A8978",
    "toprak": "#8C5A3C",
}


@dataclass(frozen=True)
class SlotColorRecommendation:
    slot: OutfitSlot
    harmony_type: HarmonyType
    harmony_label_tr: str
    target_colors: tuple[str, ...]
    primary_hex: str


@dataclass(frozen=True)
class ColorHarmonyPlan:
    dominant_color: str
    anchor_hex: str
    anchor_hsl: tuple[float, float, float]
    is_neutral: bool
    slot_recommendations: dict[OutfitSlot, SlotColorRecommendation]


def rgb_hex_to_hsl(hex_color: str) -> tuple[float, float, float]:
    """Convert #RRGGBB hex string into (hue_deg [0, 360), sat [0, 1], light [0, 1])."""
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) != 6:
        raise ValueError(f"Invalid hex color: {hex_color}")
    r = int(cleaned[0:2], 16) / 255.0
    g = int(cleaned[2:4], 16) / 255.0
    b = int(cleaned[4:6], 16) / 255.0

    c_max = max(r, g, b)
    c_min = min(r, g, b)
    delta = c_max - c_min
    light = (c_max + c_min) / 2.0

    if delta == 0.0:
        return (0.0, 0.0, round(light, 4))

    sat = delta / (1.0 - abs(2.0 * light - 1.0))
    if c_max == r:
        hue = 60.0 * (((g - b) / delta) % 6.0)
    elif c_max == g:
        hue = 60.0 * (((b - r) / delta) + 2.0)
    else:
        hue = 60.0 * (((r - g) / delta) + 4.0)
    return (round(hue % 360.0, 2), round(min(max(sat, 0.0), 1.0), 4), round(light, 4))


def hsl_to_rgb_hex(hue_deg: float, sat: float, light: float) -> str:
    """Convert HSL (hue [0, 360), sat [0, 1], light [0, 1]) back to #RRGGBB."""
    h = hue_deg % 360.0
    s = min(max(sat, 0.0), 1.0)
    light_val = min(max(light, 0.0), 1.0)
    c = (1.0 - abs(2.0 * light_val - 1.0)) * s
    x = c * (1.0 - abs((h / 60.0) % 2.0 - 1.0))
    m = light_val - c / 2.0

    if h < 60:
        rp, gp, bp = c, x, 0.0
    elif h < 120:
        rp, gp, bp = x, c, 0.0
    elif h < 180:
        rp, gp, bp = 0.0, c, x
    elif h < 240:
        rp, gp, bp = 0.0, x, c
    elif h < 300:
        rp, gp, bp = x, 0.0, c
    else:
        rp, gp, bp = c, 0.0, x

    r = round((rp + m) * 255)
    g = round((gp + m) * 255)
    b = round((bp + m) * 255)
    return f"#{r:02X}{g:02X}{b:02X}"


def _hue_distance(h1: float, h2: float) -> float:
    diff = abs(h1 - h2) % 360.0
    return min(diff, 360.0 - diff)


def _nearest_color_name(hue_deg: float, sat: float, light: float) -> tuple[str, str]:
    """Map an arbitrary HSL coordinate to the closest Turkish fashion color name."""
    if sat < 0.14 or light > 0.90 or light < 0.12:
        if light < 0.22:
            return ("siyah", CAPSULE_NEUTRALS["siyah"])
        if light > 0.86:
            return ("ekru", CAPSULE_NEUTRALS["ekru"])
        if light < 0.45:
            return ("antrasit", "#3A3E44")
        return ("gri", "#80848A")

    candidates = [
        ("kırmızı", "#A83232"),
        ("turuncu", "#D16A33"),
        ("toprak", CAPSULE_NEUTRALS["toprak"]),
        ("taba", "#A66A3E"),
        ("vizon", CAPSULE_NEUTRALS["vizon"]),
        ("hardal", "#C4912A"),
        ("haki", "#5D6547"),
        ("yeşil", "#3D6B4F"),
        ("mavi", "#3B6FA0"),
        ("lacivert", CAPSULE_NEUTRALS["lacivert"]),
        ("mor", "#6B4C7E"),
        ("bordo", "#6E2332"),
        ("pembe", "#D48A9A"),
    ]

    best_name, best_hex = candidates[0]
    best_score = float("inf")
    for name, hx in candidates:
        ch, cs, cl = rgb_hex_to_hsl(hx)
        score = _hue_distance(hue_deg, ch) * 1.4 + abs(light - cl) * 90.0 + abs(sat - cs) * 40.0
        if score < best_score:
            best_score = score
            best_name, best_hex = name, hx
    return (best_name, best_hex)


def infer_dominant_color(
    explicit_color: str | None,
    title: str | None = None,
) -> tuple[str, str]:
    """Resolve dominant color name and hex from explicit color or product title keywords."""
    if explicit_color:
        raw = explicit_color.strip().lower()
        if raw.startswith("#") and len(raw) == 7:
            try:
                h, s, light = rgb_hex_to_hsl(raw)
                name, _ = _nearest_color_name(h, s, light)
                return (name, raw.upper())
            except ValueError:
                pass
        if raw in KNOWN_COLORS:
            return KNOWN_COLORS[raw]
        for key, value in KNOWN_COLORS.items():
            if key in raw:
                return value

    if title:
        title_lower = title.lower()
        # Sort longest key first so e.g. "açık mavi" matches before "mavi".
        for key in sorted(KNOWN_COLORS.keys(), key=len, reverse=True):
            if key in title_lower:
                return KNOWN_COLORS[key]

    return ("lacivert", CAPSULE_NEUTRALS["lacivert"])


def _is_neutral_hsl(sat: float, light: float, color_name: str) -> bool:
    return (
        color_name in {"siyah", "beyaz", "ekru", "bej", "gri", "antrasit", "vizon", "toprak"}
        or sat < 0.18
        or light < 0.16
        or light > 0.88
    )


def _display_cap(word: str) -> str:
    return word[0].upper() + word[1:] if word else word


def build_color_harmony_plan(
    dominant_color: str | None,
    *,
    title: str | None,
    slots: list[OutfitSlot],
    occasion: OutfitOccasion,
) -> ColorHarmonyPlan:
    """Deterministically assign HSL harmony palette and Turkish label for each outfit slot."""
    color_name, anchor_hex = infer_dominant_color(dominant_color, title=title)
    h, s, light = rgb_hex_to_hsl(anchor_hex)
    neutral = _is_neutral_hsl(s, light, color_name)

    # Calculate deterministic HSL counterparts.
    comp_name, comp_hex = _nearest_color_name((h + 180.0) % 360.0, max(s, 0.25), 0.44)
    analog_name, analog_hex = _nearest_color_name((h + 30.0) % 360.0, max(s, 0.22), 0.50)
    mono_light = 0.78 if light < 0.45 else 0.30
    mono_name, mono_hex = _nearest_color_name(h, max(s * 0.65, 0.10), mono_light)

    # Pick capsule neutral pairing avoiding duplicating the anchor color.
    if color_name in {"ekru", "beyaz", "bej"}:
        neutral_pair = ("toprak", "vizon")
        capsule_label = "Toprak & Ekru Nötr Dengesi"
    elif color_name in {"siyah", "antrasit"}:
        neutral_pair = ("ekru", "vizon")
        capsule_label = "Siyah & Ekru Zamansız Kontrast"
    elif color_name in {"lacivert"}:
        neutral_pair = ("ekru", "toprak")
        capsule_label = "Lacivert & Ekru Kapsül Uyumu"
    elif color_name in {"toprak", "kahve", "taba", "vizon"}:
        neutral_pair = ("ekru", "lacivert")
        capsule_label = "Toprak & Ekru Nötr Dengesi"
    else:
        neutral_pair = ("ekru", "siyah") if occasion != "evening" else ("siyah", "ekru")
        capsule_label = f"{_display_cap(color_name)} & Ekru Kapsül Dengesi"

    primary_neutral = neutral_pair[0]
    secondary_neutral = neutral_pair[1]

    slot_recs: dict[OutfitSlot, SlotColorRecommendation] = {}
    for idx, slot in enumerate(slots):
        if idx == 0:
            if neutral:
                # Anchor is neutral: pair cleanly with a second capsule neutral + subtle tone.
                target_colors = (primary_neutral, secondary_neutral)
                slot_recs[slot] = SlotColorRecommendation(
                    slot=slot,
                    harmony_type="capsule_neutral",
                    harmony_label_tr=capsule_label,
                    target_colors=target_colors,
                    primary_hex=CAPSULE_NEUTRALS.get(primary_neutral, "#F3EDE2"),
                )
            else:
                # Colorful anchor: keep main garment slot balanced with capsule neutral.
                slot_recs[slot] = SlotColorRecommendation(
                    slot=slot,
                    harmony_type="capsule_neutral",
                    harmony_label_tr=capsule_label,
                    target_colors=(primary_neutral, secondary_neutral),
                    primary_hex=CAPSULE_NEUTRALS.get(primary_neutral, "#F3EDE2"),
                )
        elif idx == 1:
            if slot == "shoes":
                if occasion == "evening":
                    shoe_color = "siyah" if color_name != "siyah" else "vizon"
                    slot_recs[slot] = SlotColorRecommendation(
                        slot=slot,
                        harmony_type="monochromatic",
                        harmony_label_tr=f"Ton-sür-Ton {_display_cap(shoe_color)} Zarafeti",
                        target_colors=(shoe_color, "ekru"),
                        primary_hex=CAPSULE_NEUTRALS[shoe_color],
                    )
                elif neutral:
                    slot_recs[slot] = SlotColorRecommendation(
                        slot=slot,
                        harmony_type="analogous",
                        harmony_label_tr=f"{_display_cap(analog_name)} Komşu Ton Uyumu",
                        target_colors=(secondary_neutral, analog_name),
                        primary_hex=CAPSULE_NEUTRALS.get(secondary_neutral, analog_hex),
                    )
                else:
                    slot_recs[slot] = SlotColorRecommendation(
                        slot=slot,
                        harmony_type="monochromatic",
                        harmony_label_tr=f"Ton-sür-Ton {_display_cap(mono_name)} Geçişi",
                        target_colors=(mono_name, primary_neutral),
                        primary_hex=mono_hex,
                    )
            else:
                slot_recs[slot] = SlotColorRecommendation(
                    slot=slot,
                    harmony_type="analogous",
                    harmony_label_tr=f"{_display_cap(analog_name)} Komşu Renk Uyumu",
                    target_colors=(analog_name, secondary_neutral),
                    primary_hex=analog_hex,
                )
        else:
            if neutral:
                accent_color = (
                    "toprak" if color_name not in {"toprak", "kahve", "taba"} else "lacivert"
                )
                slot_recs[slot] = SlotColorRecommendation(
                    slot=slot,
                    harmony_type="capsule_neutral",
                    harmony_label_tr=f"{_display_cap(accent_color)} Kapsül Vurgu",
                    target_colors=(accent_color, "vizon"),
                    primary_hex=CAPSULE_NEUTRALS[accent_color],
                )
            else:
                slot_recs[slot] = SlotColorRecommendation(
                    slot=slot,
                    harmony_type="complementary",
                    harmony_label_tr=f"{_display_cap(comp_name)} Tamamlayıcı Kontrast",
                    target_colors=(comp_name, secondary_neutral),
                    primary_hex=comp_hex,
                )

    return ColorHarmonyPlan(
        dominant_color=color_name,
        anchor_hex=anchor_hex,
        anchor_hsl=(h, s, light),
        is_neutral=neutral,
        slot_recommendations=slot_recs,
    )
