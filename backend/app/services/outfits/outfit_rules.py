"""F9-1: Deterministic category completion matrix with season and occasion filters."""

from collections.abc import Sequence
from dataclasses import dataclass

from app.schemas.outfit import OutfitOccasion, OutfitSeason, OutfitSlot
from app.services.fit.categories import CanonicalCategory


@dataclass(frozen=True)
class SlotRule:
    slot: OutfitSlot
    category_label_tr: str
    default_item_noun_tr: str
    fabric_hint_tr: str
    style_hint_tr: str


_SLOT_TEMPLATES: dict[
    tuple[OutfitSlot, OutfitOccasion, OutfitSeason],
    tuple[str, str, str, str],
] = {
    # LOWER
    ("lower", "casual", "yaz"): ("Pantolon", "bol paça pantolon", "keten", "rahat"),
    ("lower", "casual", "kis"): ("Pantolon", "straight pantolon", "kalın pamuklu", "günlük"),
    ("lower", "casual", "mevsimlik"): ("Pantolon", "yüksek bel pantolon", "gabardin", "rahat"),
    ("lower", "office", "yaz"): ("Pantolon", "kumaş pantolon", "nefes alan keten", "ofis"),
    ("lower", "office", "kis"): ("Pantolon", "yünlü kumaş pantolon", "yün karışımlı", "klasik"),
    ("lower", "office", "mevsimlik"): ("Pantolon", "pilili kumaş pantolon", "krep", "şık"),
    ("lower", "evening", "yaz"): ("Etek", "midi etek", "saten", "zarif"),
    ("lower", "evening", "kis"): ("Pantolon", "yüksek bel kumaş pantolon", "saten dokulu", "davet"),
    ("lower", "evening", "mevsimlik"): ("Etek", "midi kalem etek", "saten", "şık"),
    # UPPER
    ("upper", "casual", "yaz"): ("Üst Giyim", "basic tişört", "pamuklu", "rahat"),
    ("upper", "casual", "kis"): ("Üst Giyim", "triko kazak", "yumuşak yün", "sıcak"),
    ("upper", "casual", "mevsimlik"): ("Üst Giyim", "gömlek", "poplin", "rahat"),
    ("upper", "office", "yaz"): ("Gömlek", "kısa kollu bluz", "keten", "düzenli"),
    ("upper", "office", "kis"): ("Gömlek", "boğazlı triko", "ince triko", "klasik"),
    ("upper", "office", "mevsimlik"): ("Gömlek", "düğmeli gömlek", "pamuklu poplin", "şık"),
    ("upper", "evening", "yaz"): ("Bluz", "askılı bluz", "saten", "zarif"),
    ("upper", "evening", "kis"): ("Bluz", "dökümlü bluz", "kadife", "davet"),
    ("upper", "evening", "mevsimlik"): ("Bluz", "dökümlü bluz", "saten", "şık"),
    # SHOES
    ("shoes", "casual", "yaz"): ("Ayakkabı", "sandalet", "deri", "konforlu"),
    ("shoes", "casual", "kis"): ("Ayakkabı", "chelsea bot", "deri", "sıcak"),
    ("shoes", "casual", "mevsimlik"): ("Ayakkabı", "sneaker", "minimal deri", "günlük"),
    ("shoes", "office", "yaz"): ("Ayakkabı", "babet", "yumuşak deri", "zarif"),
    ("shoes", "office", "kis"): ("Ayakkabı", "topuklu bot", "deri", "klasik"),
    ("shoes", "office", "mevsimlik"): ("Ayakkabı", "loafer", "mat deri", "şık"),
    ("shoes", "evening", "yaz"): ("Ayakkabı", "ince bantlı topuklu", "saten", "zarif"),
    ("shoes", "evening", "kis"): ("Ayakkabı", "stiletto", "rugansız deri", "davet"),
    ("shoes", "evening", "mevsimlik"): ("Ayakkabı", "topuklu ayakkabı", "süet", "şık"),
    # BAG
    ("bag", "casual", "yaz"): ("Çanta", "omuz çantası", "hasır dokulu", "hafif"),
    ("bag", "casual", "kis"): ("Çanta", "çapraz çanta", "yumuşak deri", "günlük"),
    ("bag", "casual", "mevsimlik"): ("Çanta", "tote çanta", "kanvas", "pratik"),
    ("bag", "office", "yaz"): ("Çanta", "omuz çantası", "yapılı deri", "ofis"),
    ("bag", "office", "kis"): ("Çanta", "evrak çantası", "mat deri", "klasik"),
    ("bag", "office", "mevsimlik"): ("Çanta", "tote çanta", "minimal deri", "düzenli"),
    ("bag", "evening", "yaz"): ("Çanta", "clutch çanta", "metalik dokulu", "zarif"),
    ("bag", "evening", "kis"): ("Çanta", "mini el çantası", "süet", "davet"),
    ("bag", "evening", "mevsimlik"): ("Çanta", "zincirli omuz çantası", "saten", "şık"),
    # OUTERWEAR
    ("outerwear", "casual", "yaz"): ("Dış Giyim", "gömlek ceket", "ince keten", "hafif"),
    ("outerwear", "casual", "kis"): ("Dış Giyim", "kaşe kaban", "yün karışımlı", "sıcak"),
    ("outerwear", "casual", "mevsimlik"): (
        "Dış Giyim",
        "trençkot",
        "su itici gabardin",
        "katmanlı",
    ),
    ("outerwear", "office", "yaz"): ("Dış Giyim", "blazer ceket", "ince keten", "şık"),
    ("outerwear", "office", "kis"): ("Dış Giyim", "uzun kaşe kaban", "yün", "klasik"),
    ("outerwear", "office", "mevsimlik"): ("Dış Giyim", "blazer ceket", "krep", "ofis"),
    ("outerwear", "evening", "yaz"): ("Dış Giyim", "şal ceket", "ince şifon", "zarif"),
    ("outerwear", "evening", "kis"): ("Dış Giyim", "kruvaze kaban", "kaşmir dokulu", "davet"),
    ("outerwear", "evening", "mevsimlik"): (
        "Dış Giyim",
        "kısa blazer ceket",
        "saten yakalı",
        "şık",
    ),
}


def infer_season(
    season_tags: Sequence[str] | None,
    requested_season: OutfitSeason | None = None,
) -> OutfitSeason:
    """Resolve canonical Turkish season from explicit request or product tags."""
    if requested_season is not None:
        return requested_season
    tags_lower = " ".join(tag.lower() for tag in (season_tags or []))
    if any(k in tags_lower for k in ("yaz", "summer", "ilkbahar-yaz", "keten", "şort")):
        return "yaz"
    if any(k in tags_lower for k in ("kış", "kis", "winter", "sonbahar-kış", "yün", "kaşe")):
        return "kis"
    return "mevsimlik"


def _pick_third_slot_for_pair(season: OutfitSeason, occasion: OutfitOccasion) -> OutfitSlot:
    """Choose outerwear for cooler/layered contexts and bag for warm/evening contexts."""
    if season == "kis":
        return "outerwear"
    if season == "mevsimlik" and occasion in ("office", "casual"):
        return "outerwear"
    return "bag"


def select_complementary_slots(
    anchor_category: CanonicalCategory,
    *,
    occasion: OutfitOccasion,
    season: OutfitSeason,
) -> list[SlotRule]:
    """Return exactly 3 complementary slots matching the F9-1 matrix.

    - upper     -> lower + shoes + bag/outerwear
    - lower     -> upper + shoes + bag/outerwear
    - dress     -> shoes + bag + outerwear
    - outerwear -> upper + lower + shoes
    """
    third_slot = _pick_third_slot_for_pair(season, occasion)

    if anchor_category == "upper":
        slot_order: tuple[OutfitSlot, OutfitSlot, OutfitSlot] = ("lower", "shoes", third_slot)
    elif anchor_category == "lower":
        slot_order = ("upper", "shoes", third_slot)
    elif anchor_category == "dress":
        slot_order = ("shoes", "bag", "outerwear")
    else:
        slot_order = ("upper", "lower", "shoes")

    rules: list[SlotRule] = []
    for slot in slot_order:
        category_label_tr, noun_tr, fabric_tr, style_tr = _SLOT_TEMPLATES[(slot, occasion, season)]
        rules.append(
            SlotRule(
                slot=slot,
                category_label_tr=category_label_tr,
                default_item_noun_tr=noun_tr,
                fabric_hint_tr=fabric_tr,
                style_hint_tr=style_tr,
            )
        )
    return rules
