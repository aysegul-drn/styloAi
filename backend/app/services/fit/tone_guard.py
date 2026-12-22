"""F5-4: Ethical tone guard for Turkish fit explanations.

Rejects weight/diet/body-shaming language so explanations focus solely on
garment cut, ease, fabric, and proportions.
"""

import re
import unicodedata

from app.schemas.fit import FitExplanation

# Normalized lowercase terms/stems that must never appear in user-facing explanations.
BANNED_PHRASES: tuple[str, ...] = (
    "kilo ver",
    "zayıfla",
    "zayifla",
    "diyet",
    "şişman",
    "sisman",
    "kilolu",
    "obez",
    "fazlalık",
    "fazlalik",
    "göbeğini",
    "gobegini",
    "göbek",
    "gobek",
    "basenini gizle",
    "kusurunu",
    "kusurları",
    "kusurlari",
    "selülit",
    "selulit",
    "çirkin",
    "cirkin",
    "yakışmaz",
    "yakismaz",
    "kötü gösterir",
    "kotu gosterir",
    "kalın gösterir",
    "kalin gosterir",
    "ince görünmek için",
    "ince gorunmek icin",
)


def _normalize_tr(text: str) -> str:
    # Handle Turkish capital I/İ before lowercasing
    replaced = text.replace("İ", "i").replace("I", "ı")
    lowered = replaced.lower()
    # Collapse whitespace
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", lowered)).strip()


def find_tone_violations(text: str) -> list[str]:
    normalized = _normalize_tr(text)
    return [phrase for phrase in BANNED_PHRASES if phrase in normalized]


def is_explanation_tone_safe(explanation: FitExplanation) -> bool:
    combined_parts = [
        *explanation.why_it_fits,
        *explanation.watch_outs,
        explanation.size_advice,
    ]
    return all(not find_tone_violations(part) for part in combined_parts)
