"""F6-4: Garment category validator, SSRF-safe downloader, and image preprocessor.

Responsibilities:
1. Map product category/title to VTON category (`upper_body | lower_body | dresses`) and
   reject unsupported non-garment categories (shoes, bags, jewelry, cosmetics, accessories)
   with 422 `UNSUPPORTED_GARMENT_CATEGORY` BEFORE entering the GPU queue.
2. Fetch garment image via SSRF-hardened HTTPS downloader (DNS pinning, allowlist, redirect
   hop validation, byte/time cap) or private bucket `ObjectStorage`.
3. Verify magic bytes, strip EXIF/metadata, suppress perimeter background noise, center-align
   the garment silhouette, and resize to `max 1024px` WebP.
"""

import asyncio
import hashlib
import io
import uuid
from dataclasses import dataclass
from typing import Protocol
from urllib.parse import urljoin, urlsplit

import httpx
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import settings
from app.core.errors import AppError
from app.schemas.tryon import GarmentCategory
from app.services.photo_pipeline import detect_magic_image_format
from app.services.ssrf import (
    DnsResolver,
    _build_pinned_url,
    normalize_product_url,
    resolve_and_validate_host,
)
from app.services.storage import ObjectStorage

_TR_FOLD_TABLE = str.maketrans(
    {
        "ı": "i",
        "İ": "i",
        "ş": "s",
        "Ş": "s",
        "ğ": "g",
        "Ğ": "g",
        "ü": "u",
        "Ü": "u",
        "ö": "o",
        "Ö": "o",
        "ç": "c",
        "Ç": "c",
    }
)

_UNSUPPORTED_CATEGORY_KEYWORDS: tuple[str, ...] = (
    "ayakkabi",
    "sneaker",
    "bot",
    "cizme",
    "topuklu",
    "sandalet",
    "terlik",
    "loafer",
    "babet",
    "mokasen",
    "shoe",
    "shoes",
    "footwear",
    "boot",
    "boots",
    "heel",
    "heels",
    "canta",
    "sirt cantasi",
    "cuzdan",
    "valiz",
    "bavul",
    "bag",
    "bags",
    "handbag",
    "backpack",
    "wallet",
    "clutch",
    "takh",
    "taki",
    "mucevher",
    "kolye",
    "kupe",
    "bileklik",
    "yuzuk",
    "bros",
    "saat",
    "gozluk",
    "gunes gozlugu",
    "sapka",
    "bere",
    "atki",
    "sal",
    "esarp",
    "kemer",
    "kravat",
    "papyon",
    "corap",
    "eldiven",
    "jewelry",
    "jewellery",
    "necklace",
    "earring",
    "bracelet",
    "ring",
    "watch",
    "sunglasses",
    "glasses",
    "eyewear",
    "hat",
    "beanie",
    "scarf",
    "belt",
    "socks",
    "gloves",
    "aksesuar",
    "accessory",
    "accessories",
    "kozmetik",
    "parfum",
    "makyaj",
    "ruj",
    "fondoten",
    "maskara",
    "krem",
    "sampuan",
    "serum",
    "losyon",
    "cilt bakim",
    "sac bakim",
    "cosmetic",
    "cosmetics",
    "perfume",
    "fragrance",
    "makeup",
    "skincare",
    "beauty",
    "ev tekstili",
    "nevresim",
    "havlu",
    "perde",
    "hali",
    "elektronik",
)

_DRESS_KEYWORDS: tuple[str, ...] = (
    "dresses",
    "dress",
    "one-piece",
    "one_piece",
    "elbise",
    "tulum",
    "jumpsuit",
    "salopet",
    "abiye",
    "kaftan",
)

_LOWER_BODY_KEYWORDS: tuple[str, ...] = (
    "lower_body",
    "lower",
    "bottom",
    "bottoms",
    "alt giyim",
    "pantolon",
    "jean",
    "jeans",
    "denim",
    "trousers",
    "pants",
    "etek",
    "skirt",
    "sort",
    "shorts",
    "bermuda",
    "tayt",
    "legging",
    "leggings",
    "jogger",
    "esofman alti",
    "chino",
    "kapri",
)

_UPPER_BODY_KEYWORDS: tuple[str, ...] = (
    "upper_body",
    "upper",
    "outerwear",
    "top",
    "tops",
    "ust giyim",
    "dis giyim",
    "tisort",
    "t-shirt",
    "tshirt",
    "tee",
    "gomlek",
    "shirt",
    "bluz",
    "blouse",
    "kazak",
    "sweater",
    "jumper",
    "triko",
    "knitwear",
    "hirka",
    "cardigan",
    "ceket",
    "jacket",
    "blazer",
    "mont",
    "kaban",
    "palto",
    "coat",
    "trenckot",
    "trench",
    "parka",
    "pardosu",
    "sweatshirt",
    "hoodie",
    "kapusonlu",
    "yelek",
    "vest",
    "bustiyer",
    "crop",
    "atlet",
    "polo",
    "tunik",
)


def _fold_text(value: str | None) -> str:
    if not value:
        return ""
    folded = value.translate(_TR_FOLD_TABLE).lower()
    return " ".join(folded.replace("/", " ").replace("-", " ").replace("_", " ").split())


def _contains_keyword(haystack: str, keyword: str) -> bool:
    kw = _fold_text(keyword)
    if not kw or not haystack:
        return False
    padded_hay = f" {haystack} "
    padded_kw = f" {kw} "
    return padded_kw in padded_hay


def map_to_vton_garment_category(
    raw_category: str | None,
    title: str | None = None,
) -> GarmentCategory:
    """Map product category/title to VTON category or reject unsupported categories (422)."""
    cat_folded = _fold_text(raw_category)
    title_folded = _fold_text(title)
    combined = f"{cat_folded} {title_folded}".strip()

    for bad_kw in _UNSUPPORTED_CATEGORY_KEYWORDS:
        if _contains_keyword(cat_folded, bad_kw) or _contains_keyword(title_folded, bad_kw):
            raise AppError(
                code="UNSUPPORTED_GARMENT_CATEGORY",
                message=(
                    "Sanal giydirme yalnızca üst giyim, alt giyim ve elbise/tulum "
                    "kategorilerini destekler; ayakkabı, çanta, takı ve kozmetik desteklenmez."
                ),
                status_code=422,
            )

    raw_exact = (raw_category or "").strip().lower()
    if raw_exact in ("upper_body", "upper", "outerwear"):
        return "upper_body"
    if raw_exact in ("lower_body", "lower"):
        return "lower_body"
    if raw_exact in ("dresses", "dress"):
        return "dresses"

    for source in (cat_folded, combined):
        for kw in _DRESS_KEYWORDS:
            if _contains_keyword(source, kw):
                return "dresses"
        for kw in _LOWER_BODY_KEYWORDS:
            if _contains_keyword(source, kw):
                return "lower_body"
        for kw in _UPPER_BODY_KEYWORDS:
            if _contains_keyword(source, kw):
                return "upper_body"

    raise AppError(
        code="UNSUPPORTED_GARMENT_CATEGORY",
        message=(
            "Ürün kategorisi sanal giydirme için uygun değil. "
            "Yalnızca üst giyim, alt giyim ve elbise ürünleri giydirilebilir."
        ),
        status_code=422,
    )


@dataclass(frozen=True)
class PreprocessedGarment:
    webp_bytes: bytes
    width: int
    height: int
    sha256: str
    garment_category: GarmentCategory


class SafeGarmentImageFetcher(Protocol):
    async def fetch_image_bytes(self, url: str) -> bytes: ...


class HttpxSafeGarmentImageFetcher:
    """SSRF-protected HTTPS garment image downloader with DNS pinning and redirect checks."""

    def __init__(
        self,
        *,
        dns_resolver: DnsResolver | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        allowlist: list[str] | None = None,
    ) -> None:
        self._dns_resolver = dns_resolver
        self._transport = transport
        self._allowlist = (
            allowlist if allowlist is not None else settings.product_image_allowed_domains_list
        )

    async def fetch_image_bytes(self, url: str) -> bytes:
        current_url = normalize_product_url(url, self._allowlist)
        max_redirects = settings.product_max_redirects
        max_bytes = settings.garment_image_max_bytes
        timeout = settings.product_fetch_timeout_seconds

        async with httpx.AsyncClient(
            follow_redirects=False,
            timeout=httpx.Timeout(timeout),
            transport=self._transport,
        ) as client:
            for _ in range(max_redirects + 1):
                parts = urlsplit(current_url)
                hostname = parts.hostname or ""
                pinned_ip = await resolve_and_validate_host(hostname, self._dns_resolver)
                pinned_url = _build_pinned_url(current_url, pinned_ip)

                headers = {
                    "Host": hostname,
                    "User-Agent": "StyloAIBot/1.0 (+https://styloai.app)",
                    "Accept": "image/webp,image/png,image/jpeg,image/*;q=0.8",
                }
                try:
                    async with client.stream(
                        "GET",
                        pinned_url,
                        headers=headers,
                        extensions={"sni_hostname": hostname},
                    ) as response:
                        if response.status_code in (301, 302, 303, 307, 308):
                            location = response.headers.get("location")
                            if not location:
                                raise AppError(
                                    code="GARMENT_IMAGE_FETCH_FAILED",
                                    message="Ürün görseli yönlendirmesi eksik.",
                                    status_code=422,
                                )
                            next_url = urljoin(current_url, location)
                            current_url = normalize_product_url(next_url, self._allowlist)
                            continue

                        if response.status_code >= 400:
                            raise AppError(
                                code="GARMENT_IMAGE_FETCH_FAILED",
                                message="Ürün görseli indirilemedi.",
                                status_code=422,
                            )

                        content_length = response.headers.get("content-length")
                        if (
                            content_length
                            and content_length.isdigit()
                            and int(content_length) > max_bytes
                        ):
                            raise AppError(
                                code="GARMENT_IMAGE_TOO_LARGE",
                                message="Ürün görseli izin verilen boyut sınırını aşıyor.",
                                status_code=422,
                            )

                        chunks: list[bytes] = []
                        total = 0
                        async for chunk in response.aiter_bytes():
                            total += len(chunk)
                            if total > max_bytes:
                                raise AppError(
                                    code="GARMENT_IMAGE_TOO_LARGE",
                                    message="Ürün görseli izin verilen boyut sınırını aşıyor.",
                                    status_code=422,
                                )
                            chunks.append(chunk)
                        return b"".join(chunks)
                except httpx.TimeoutException as exc:
                    raise AppError(
                        code="GARMENT_IMAGE_FETCH_TIMEOUT",
                        message="Ürün görseli indirilirken zaman aşımı oluştu.",
                        status_code=504,
                    ) from exc
                except httpx.HTTPError as exc:
                    raise AppError(
                        code="GARMENT_IMAGE_FETCH_FAILED",
                        message="Ürün görseline bağlanılamadı.",
                        status_code=422,
                    ) from exc

        raise AppError(
            code="TOO_MANY_REDIRECTS",
            message="Ürün görseli bağlantısı çok fazla yönlendirme içeriyor.",
            status_code=422,
        )


def _clean_background_and_center_garment(
    rgb_img: Image.Image,
    *,
    max_dimension: int,
) -> Image.Image:
    """Suppress background border noise, crop foreground garment, center-pad, and cap to 1024px."""
    arr = np.asarray(rgb_img, dtype=np.float32)
    h, w, _ = arr.shape

    border_pixels = np.concatenate(
        [
            arr[0, :, :],
            arr[h - 1, :, :],
            arr[:, 0, :],
            arr[:, w - 1, :],
        ],
        axis=0,
    )
    bg_median = np.median(border_pixels, axis=0)
    dist = np.linalg.norm(arr - bg_median, axis=2)

    fg_mask = dist > 22.0
    cleaned = arr.copy()
    # Replace low-amplitude background noise with clean uniform studio white.
    cleaned[~fg_mask] = 255.0

    ys, xs = np.where(fg_mask)
    if ys.size >= 16 and xs.size >= 16:
        pad_y = max(8, int(h * 0.05))
        pad_x = max(8, int(w * 0.05))
        y0 = max(0, int(ys.min()) - pad_y)
        y1 = min(h, int(ys.max()) + 1 + pad_y)
        x0 = max(0, int(xs.min()) - pad_x)
        x1 = min(w, int(xs.max()) + 1 + pad_x)
        cropped_arr = cleaned[y0:y1, x0:x1, :]
    else:
        cropped_arr = cleaned

    ch, cw, _ = cropped_arr.shape
    canvas_side = max(ch, cw)
    centered = np.full((canvas_side, canvas_side, 3), 255, dtype=np.uint8)
    top = (canvas_side - ch) // 2
    left = (canvas_side - cw) // 2
    centered[top : top + ch, left : left + cw, :] = np.clip(cropped_arr, 0, 255).astype(np.uint8)

    result_img = Image.fromarray(centered, mode="RGB")
    if canvas_side > max_dimension:
        result_img = result_img.resize((max_dimension, max_dimension), Image.Resampling.LANCZOS)
    return result_img


def preprocess_garment_image_bytes(
    raw_bytes: bytes,
    *,
    garment_category: GarmentCategory,
    max_dimension: int | None = None,
) -> PreprocessedGarment:
    """Validate magic bytes, strip EXIF, clean border noise, center, and cap to 1024px WebP."""
    if not raw_bytes:
        raise AppError(
            code="INVALID_GARMENT_IMAGE",
            message="Ürün görseli boş veya okunamadı.",
            status_code=422,
        )
    if len(raw_bytes) > settings.garment_image_max_bytes:
        raise AppError(
            code="GARMENT_IMAGE_TOO_LARGE",
            message="Ürün görseli izin verilen boyut sınırını aşıyor.",
            status_code=422,
        )

    if detect_magic_image_format(raw_bytes) is None:
        raise AppError(
            code="INVALID_GARMENT_IMAGE",
            message="Desteklenmeyen veya bozuk ürün görseli formatı (yalnızca JPEG, PNG, WebP).",
            status_code=422,
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as opened:
            transposed = ImageOps.exif_transpose(opened)
            rgb_source = transposed.convert("RGB")
            w, h = rgb_source.size
            if w < 64 or h < 64:
                raise AppError(
                    code="GARMENT_IMAGE_TOO_SMALL",
                    message="Ürün görseli çözünürlüğü sanal giydirme için çok düşük.",
                    status_code=422,
                )
            # Copy pixel data into a clean EXIF-free Image instance
            clean_rgb = Image.new("RGB", (w, h))
            clean_rgb.paste(rgb_source)
    except AppError:
        raise
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise AppError(
            code="INVALID_GARMENT_IMAGE",
            message="Ürün görseli çözümlenemedi.",
            status_code=422,
        ) from exc

    cap = max_dimension or settings.garment_image_max_dimension
    optimized = _clean_background_and_center_garment(clean_rgb, max_dimension=cap)

    out_buf = io.BytesIO()
    optimized.save(out_buf, format="WEBP", quality=88, method=4)
    webp_bytes = out_buf.getvalue()
    digest = hashlib.sha256(webp_bytes).hexdigest()

    return PreprocessedGarment(
        webp_bytes=webp_bytes,
        width=optimized.width,
        height=optimized.height,
        sha256=digest,
        garment_category=garment_category,
    )


async def load_and_preprocess_garment(
    *,
    user_id: uuid.UUID,
    raw_category: str | None,
    product_title: str | None,
    image_url: str | None,
    garment_object_key: str | None,
    storage: ObjectStorage,
    image_fetcher: SafeGarmentImageFetcher,
) -> PreprocessedGarment:
    garment_category = map_to_vton_garment_category(raw_category, product_title)

    if garment_object_key:
        raw_bytes = await storage.get_private_object_bytes(
            requesting_user_id=user_id,
            object_key=garment_object_key,
        )
    elif image_url:
        raw_bytes = await image_fetcher.fetch_image_bytes(image_url)
    else:
        raise AppError(
            code="GARMENT_IMAGE_MISSING",
            message="Sanal giydirme için ürün görseli bulunamadı.",
            status_code=422,
        )

    return await asyncio.to_thread(
        preprocess_garment_image_bytes,
        raw_bytes,
        garment_category=garment_category,
    )


def get_safe_garment_image_fetcher() -> SafeGarmentImageFetcher:
    return HttpxSafeGarmentImageFetcher()
