import html as html_lib
import io
import json
import re
from typing import Any
from urllib.parse import urlsplit

from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import settings
from app.core.errors import AppError
from app.schemas.product import FabricComponent, FitType, ParsedProductPayload, StretchType

_JSONLD_RE = re.compile(
    r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)
_META_RE = re.compile(r"<meta\s+([^>]+)>", re.IGNORECASE)
_ATTR_RE = re.compile(r'([a-zA-Z0-9_:-]+)\s*=\s*(["\'])(.*?)\2', re.DOTALL)
_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
_TAG_STRIP_RE = re.compile(r"<[^>]+>")
_SCRIPT_STYLE_RE = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)

_FABRIC_PCT_BEFORE_RE = re.compile(
    r"%\s*(\d{1,3}(?:[.,]\d+)?)\s*([a-zA-ZçğıöşüÇĞİÖŞÜ]+)",
    re.IGNORECASE,
)
_FABRIC_PCT_AFTER_RE = re.compile(
    r"([a-zA-ZçğıöşüÇĞİÖŞÜ]+)\s*%\s*(\d{1,3}(?:[.,]\d+)?)",
    re.IGNORECASE,
)

_KNOWN_FIBERS = {
    "pamuk": "Pamuk",
    "cotton": "Pamuk",
    "polyester": "Polyester",
    "elastan": "Elastan",
    "elastane": "Elastan",
    "spandex": "Elastan",
    "likra": "Elastan",
    "viskon": "Viskon",
    "viscose": "Viskon",
    "keten": "Keten",
    "linen": "Keten",
    "yun": "Yün",
    "yün": "Yün",
    "wool": "Yün",
    "naylon": "Naylon",
    "nylon": "Naylon",
    "akrilik": "Akrilik",
    "acrylic": "Akrilik",
    "ipek": "İpek",
    "silk": "İpek",
    "modal": "Modal",
    "lyocell": "Lyocell",
    "tencel": "Lyocell",
}

_CATEGORY_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("elbise", ("elbise", "dress", "tunik")),
    ("pantolon", ("pantolon", "jean", "denim", "trousers", "tayt", "jogger", "şort", "sort")),
    ("etek", ("etek", "skirt")),
    ("ceket", ("ceket", "blazer", "mont", "kaban", "trençkot", "trenckot", "hırka", "hirka")),
    ("gomlek", ("gömlek", "gomlek", "shirt", "bluz", "blouse")),
    ("kazak", ("kazak", "triko", "sweatshirt", "hoodie", "sweater")),
    ("tisort", ("tişört", "tisort", "t-shirt", "tshirt", "atlet", "crop")),
]


def compute_confirmation_status(
    payload: ParsedProductPayload,
) -> tuple[bool, list[str]]:
    missing: list[str] = []
    if not payload.fabric:
        missing.append("fabric")
    if payload.fit is None:
        missing.append("fit")
    needs_confirmation = (
        payload.confidence < settings.product_low_confidence_threshold or len(missing) > 0
    )
    return needs_confirmation, missing


def _infer_category(text: str) -> str:
    lowered = text.lower()
    for category, keywords in _CATEGORY_KEYWORDS:
        if any(kw in lowered for kw in keywords):
            return category
    return "ust"


def _infer_fit(text: str) -> FitType | None:
    lowered = text.lower()
    if any(k in lowered for k in ("oversize", "bol kesim", "relaxed fit", "geniş kalıp")):
        return "oversize"
    if any(k in lowered for k in ("slim fit", "dar kesim", "skinny", "vücuda oturan")):
        return "slim"
    if any(k in lowered for k in ("regular fit", "normal kalıp", "standart kalıp", "rahat kalıp")):
        return "regular"
    return None


def _infer_neckline(text: str) -> str | None:
    lowered = text.lower()
    if "v yaka" in lowered or "v-yaka" in lowered:
        return "v_yaka"
    if "bisiklet yaka" in lowered:
        return "bisiklet_yaka"
    if "polo yaka" in lowered:
        return "polo_yaka"
    if "balıkçı yaka" in lowered or "boğazlı" in lowered:
        return "bogazli"
    if "gömlek yaka" in lowered:
        return "gomlek_yaka"
    return None


def _infer_fabric(text: str) -> list[FabricComponent]:
    components: list[FabricComponent] = []
    seen: set[str] = set()

    for pct_str, raw_name in _FABRIC_PCT_BEFORE_RE.findall(text):
        canonical = _KNOWN_FIBERS.get(raw_name.lower())
        if canonical and canonical not in seen:
            seen.add(canonical)
            components.append(FabricComponent(name=canonical, pct=float(pct_str.replace(",", "."))))

    if not components:
        for raw_name, pct_str in _FABRIC_PCT_AFTER_RE.findall(text):
            canonical = _KNOWN_FIBERS.get(raw_name.lower())
            if canonical and canonical not in seen:
                seen.add(canonical)
                components.append(
                    FabricComponent(name=canonical, pct=float(pct_str.replace(",", ".")))
                )

    if not components:
        lowered = text.lower()
        for key, canonical in _KNOWN_FIBERS.items():
            if re.search(rf"\b{re.escape(key)}\b", lowered) and canonical not in seen:
                seen.add(canonical)
                components.append(FabricComponent(name=canonical, pct=None))

    return components


def _infer_stretch(fabric: list[FabricComponent]) -> StretchType | None:
    for comp in fabric:
        if comp.name == "Elastan":
            if comp.pct is not None and comp.pct >= 4.0:
                return "high"
            return "low"
    if fabric:
        return "none"
    return None


def _parse_float(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, int | float):
        return float(value)
    if isinstance(value, str):
        cleaned = value.strip().replace(",", ".")
        match = re.search(r"\d+(?:\.\d+)?", cleaned)
        if match:
            return float(match.group(0))
    return None


def _find_product_jsonld(node: Any) -> dict[str, Any] | None:
    if isinstance(node, dict):
        raw_type = node.get("@type")
        types = raw_type if isinstance(raw_type, list) else [raw_type]
        if any(isinstance(t, str) and t.lower().endswith("product") for t in types):
            return node
        for key in ("@graph", "mainEntity", "itemListElement"):
            if key in node:
                found = _find_product_jsonld(node[key])
                if found is not None:
                    return found
    elif isinstance(node, list):
        for item in node:
            found = _find_product_jsonld(item)
            if found is not None:
                return found
    return None


def _extract_meta_tags(html_text: str) -> dict[str, str]:
    tags: dict[str, str] = {}
    for match in _META_RE.finditer(html_text):
        attrs_raw = match.group(1)
        attrs = {k.lower(): html_lib.unescape(v.strip()) for k, _, v in _ATTR_RE.findall(attrs_raw)}
        key = attrs.get("property") or attrs.get("name")
        content = attrs.get("content")
        if key and content:
            tags[key.lower()] = content
    return tags


def extract_plain_text(html_text: str) -> str:
    without_scripts = _SCRIPT_STYLE_RE.sub(" ", html_text)
    stripped = _TAG_STRIP_RE.sub(" ", without_scripts)
    return " ".join(html_lib.unescape(stripped).split())


def parse_html_structured(html_bytes: bytes, final_url: str) -> ParsedProductPayload | None:
    html_text = html_bytes.decode("utf-8", errors="replace")
    meta = _extract_meta_tags(html_text)

    jsonld_product: dict[str, Any] | None = None
    for raw_block in _JSONLD_RE.findall(html_text):
        try:
            data = json.loads(raw_block.strip())
        except json.JSONDecodeError:
            continue
        jsonld_product = _find_product_jsonld(data)
        if jsonld_product is not None:
            break

    if jsonld_product is not None:
        title = str(jsonld_product.get("name") or meta.get("og:title") or "").strip()
        if title:
            brand_obj = jsonld_product.get("brand")
            brand: str | None = None
            if isinstance(brand_obj, dict):
                brand = str(brand_obj.get("name") or "").strip() or None
            elif isinstance(brand_obj, str):
                brand = brand_obj.strip() or None

            raw_image = jsonld_product.get("image") or meta.get("og:image")
            image_url: str | None = None
            if isinstance(raw_image, list) and raw_image:
                image_url = str(raw_image[0])
            elif isinstance(raw_image, str):
                image_url = raw_image

            offers = jsonld_product.get("offers")
            if isinstance(offers, list) and offers:
                offers = offers[0]
            price: float | None = None
            currency: str | None = None
            if isinstance(offers, dict):
                price = _parse_float(offers.get("price") or offers.get("lowPrice"))
                raw_curr = offers.get("priceCurrency")
                if isinstance(raw_curr, str) and raw_curr.strip():
                    currency = raw_curr.strip().upper()

            description = str(
                jsonld_product.get("description")
                or meta.get("og:description")
                or meta.get("description")
                or ""
            )
            material = str(jsonld_product.get("material") or "")
            combined_text = f"{title} {material} {description}"
            raw_cat = str(jsonld_product.get("category") or "")
            category = _infer_category(f"{raw_cat} {title}")
            fabric = _infer_fabric(f"{material} {description} {title}")
            fit = _infer_fit(combined_text)
            neckline = _infer_neckline(combined_text)
            stretch = _infer_stretch(fabric)

            confidence = 0.72
            if price is not None:
                confidence += 0.08
            if fabric:
                confidence += 0.1
            if fit is not None:
                confidence += 0.08

            return ParsedProductPayload(
                title=title[:300],
                brand=brand[:120] if brand else None,
                category=category,
                image_url=image_url,
                price=price,
                currency=currency,
                fabric=fabric,
                fit=fit,
                neckline=neckline,
                stretch=stretch,
                source="link_jsonld",
                confidence=round(min(confidence, 0.98), 2),
            )

    og_title = (meta.get("og:title") or "").strip()
    if not og_title:
        title_match = _TITLE_RE.search(html_text)
        if title_match:
            og_title = html_lib.unescape(title_match.group(1)).strip()

    og_desc = (meta.get("og:description") or meta.get("description") or "").strip()
    og_image = meta.get("og:image")
    og_price = _parse_float(meta.get("product:price:amount") or meta.get("og:price:amount"))
    og_currency = (
        meta.get("product:price:currency") or meta.get("og:price:currency") or ""
    ).upper() or None

    if og_title and (og_image or og_price is not None or og_desc):
        combined = f"{og_title} {og_desc}"
        fabric = _infer_fabric(combined)
        fit = _infer_fit(combined)
        host = urlsplit(final_url).hostname or ""
        brand = meta.get("product:brand") or (
            host.split(".")[-2].capitalize() if "." in host else None
        )
        confidence = 0.65
        if fabric:
            confidence += 0.1
        if fit is not None:
            confidence += 0.05
        return ParsedProductPayload(
            title=og_title[:300],
            brand=brand[:120] if brand else None,
            category=_infer_category(combined),
            image_url=og_image,
            price=og_price,
            currency=og_currency,
            fabric=fabric,
            fit=fit,
            neckline=_infer_neckline(combined),
            stretch=_infer_stretch(fabric),
            source="link_og",
            confidence=round(min(confidence, 0.9), 2),
        )

    return None


def prepare_screenshot_and_hash(raw_bytes: bytes) -> tuple[bytes, str]:
    """Validate screenshot bytes, strip EXIF, resize to <=1024px WebP, and compute dHash."""
    if not raw_bytes:
        raise AppError(
            code="EMPTY_SCREENSHOT",
            message="Ekran görüntüsü boş olamaz.",
            status_code=422,
        )
    if len(raw_bytes) > settings.product_screenshot_max_bytes:
        raise AppError(
            code="SCREENSHOT_TOO_LARGE",
            message="Ekran görüntüsü en fazla 10 MB olabilir.",
            status_code=413,
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            if (img.format or "").upper() not in {"JPEG", "PNG", "WEBP"}:
                raise AppError(
                    code="UNSUPPORTED_IMAGE_FORMAT",
                    message="Yalnızca JPEG, PNG veya WEBP ekran görüntüsü desteklenir.",
                    status_code=422,
                )
            normalized = ImageOps.exif_transpose(img).convert("RGB")
    except AppError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise AppError(
            code="INVALID_IMAGE",
            message="Geçersiz veya bozuk ekran görüntüsü.",
            status_code=422,
        ) from exc

    max_dim = settings.product_screenshot_max_dimension
    if max(normalized.size) > max_dim:
        normalized.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

    # 8x8 perceptual dHash (9x8 grayscale horizontal gradient -> 64-bit hash)
    gray = normalized.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
    pixels = list(gray.getdata())
    bits = 0
    for row in range(8):
        row_offset = row * 9
        for col in range(8):
            bit = 1 if pixels[row_offset + col] > pixels[row_offset + col + 1] else 0
            bits = (bits << 1) | bit
    phash = f"phash_{bits:016x}"

    out = io.BytesIO()
    normalized.save(out, format="WEBP", quality=85, method=4)
    return out.getvalue(), phash
