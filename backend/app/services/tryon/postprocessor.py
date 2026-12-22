"""F7-4 & F7-6: VTON output safety filter, EXIF stripping, visible AI watermark, and C2PA/XMP."""

import io

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, UnidentifiedImageError

from app.core.config import settings
from app.core.errors import AppError
from app.services.photo_pipeline import detect_magic_image_format

AI_WATERMARK_LABEL_TR = "AI ile üretildi • Tahmini görünüm"
C2PA_DIGITAL_SOURCE_URI = "http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"

_XMP_PACKET_BYTES = (
    '<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>'
    '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
    '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
    '<rdf:Description rdf:about="" '
    'xmlns:iptcExt="http://iptc.org/std/Iptc4xmpExt/2008-02-29/" '
    'xmlns:c2pa="http://c2pa.org/ns/1.0/" '
    f'iptcExt:DigitalSourceType="{C2PA_DIGITAL_SOURCE_URI}" '
    'c2pa:digitalSourceType="trainedAlgorithmicMedia" '
    'c2pa:claim_generator="StyloAI/0.1"/>'
    "</rdf:RDF>"
    "</x:xmpmeta>"
    '<?xpacket end="w"?>'
).encode()


def _load_watermark_font(font_size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidate_fonts = (
        "segoeui.ttf",
        "arial.ttf",
        "DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    )
    for font_name in candidate_fonts:
        try:
            return ImageFont.truetype(font_name, size=font_size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=font_size)
    except TypeError:
        return ImageFont.load_default()


def validate_tryon_output_safety(rgb_image: Image.Image) -> None:
    """F7-6: Reject blank/corrupt generations and NSFW excessive skin-ratio outputs."""
    arr = np.asarray(rgb_image, dtype=np.float32)
    h, w, _ = arr.shape
    if w < 128 or h < 128:
        raise AppError(
            code="TRYON_OUTPUT_CORRUPTED",
            message="Üretilen sanal giydirme görseli bozuk veya çok düşük çözünürlüklü.",
            status_code=502,
        )

    r = arr[:, :, 0]
    g = arr[:, :, 1]
    b = arr[:, :, 2]
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    mean_luma = float(np.mean(luma))
    std_luma = float(np.std(luma))

    if std_luma < 3.5 or mean_luma < 8.0 or mean_luma > 252.0:
        raise AppError(
            code="TRYON_OUTPUT_CORRUPTED",
            message="Üretilen sanal giydirme görseli kalite kontrolünü geçemedi.",
            status_code=502,
        )

    # Evaluate skin-tone ratio on central body frame (excluding outer studio background margin)
    y0, y1 = int(h * 0.15), int(h * 0.85)
    x0, x1 = int(w * 0.20), int(w * 0.80)
    roi_r = r[y0:y1, x0:x1]
    roi_g = g[y0:y1, x0:x1]
    roi_b = b[y0:y1, x0:x1]

    roi_y = 0.299 * roi_r + 0.587 * roi_g + 0.114 * roi_b
    cb = 128.0 - 0.168736 * roi_r - 0.331264 * roi_g + 0.5 * roi_b
    cr = 128.0 + 0.5 * roi_r - 0.418688 * roi_g - 0.081312 * roi_b

    skin_mask = (roi_y > 40.0) & (cb >= 77.0) & (cb <= 127.0) & (cr >= 133.0) & (cr <= 173.0)
    skin_ratio = float(np.mean(skin_mask)) if skin_mask.size > 0 else 0.0

    if skin_ratio >= settings.tryon_output_max_skin_ratio:
        raise AppError(
            code="TRYON_OUTPUT_NSFW_REJECTED",
            message=(
                "Üretilen görsel içerik güvenliği politikamıza uymadığı için engellendi. "
                "Kullanım hakkınız iade edildi."
            ),
            status_code=422,
        )


def _apply_visible_ai_watermark(rgb_image: Image.Image) -> Image.Image:
    """F7-4: Draw contrast-adaptive bottom-right pill 'AI ile üretildi • Tahmini görünüm'."""
    w, h = rgb_image.size
    font_size = max(12, min(22, int(w * 0.024)))
    font = _load_watermark_font(font_size)

    probe_draw = ImageDraw.Draw(rgb_image)
    bbox = probe_draw.textbbox((0, 0), AI_WATERMARK_LABEL_TR, font=font)
    text_w = max(1, bbox[2] - bbox[0])
    text_h = max(1, bbox[3] - bbox[1])

    pad_x = max(10, int(font_size * 0.7))
    pad_y = max(6, int(font_size * 0.45))
    margin = max(12, int(min(w, h) * 0.022))

    pill_w = min(w - 2 * margin, text_w + 2 * pad_x)
    pill_h = min(h - 2 * margin, text_h + 2 * pad_y)
    x1 = w - margin
    y1 = h - margin
    x0 = max(margin, x1 - pill_w)
    y0 = max(margin, y1 - pill_h)

    patch = np.asarray(rgb_image.crop((x0, y0, x1, y1)), dtype=np.float32)
    patch_luma = float(
        np.mean(0.299 * patch[:, :, 0] + 0.587 * patch[:, :, 1] + 0.114 * patch[:, :, 2])
    )

    if patch_luma >= 135.0:
        # Bright background -> deep forest-green badge (#1B4332) with warm off-white text (#FAF9F6)
        pill_fill = (27, 67, 50, 220)
        pill_outline = (250, 249, 246, 110)
        text_fill = (250, 249, 246, 255)
    else:
        # Dark background -> warm off-white badge (#FAF9F6) with deep forest-green text (#1B4332)
        pill_fill = (250, 249, 246, 228)
        pill_outline = (27, 67, 50, 120)
        text_fill = (27, 67, 50, 255)

    base_rgba = rgb_image.convert("RGBA")
    overlay = Image.new("RGBA", base_rgba.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    radius = max(6, pill_h // 2)
    draw.rounded_rectangle(
        (x0, y0, x1, y1),
        radius=radius,
        fill=pill_fill,
        outline=pill_outline,
        width=1,
    )

    text_x = x0 + max(4, (pill_w - text_w) // 2) - bbox[0]
    text_y = y0 + max(2, (pill_h - text_h) // 2) - bbox[1]
    draw.text((text_x, text_y), AI_WATERMARK_LABEL_TR, font=font, fill=text_fill)

    composited = Image.alpha_composite(base_rgba, overlay)
    return composited.convert("RGB")


def postprocess_and_watermark_tryon_output(raw_output: bytes) -> bytes:
    """Strip EXIF, verify content safety, stamp visible AI badge, and embed C2PA/XMP WebP."""
    if not raw_output or detect_magic_image_format(raw_output) is None:
        raise AppError(
            code="INVALID_PROVIDER_OUTPUT",
            message="Sanal giydirme sağlayıcısı geçersiz görsel döndürdü.",
            status_code=502,
        )

    try:
        with Image.open(io.BytesIO(raw_output)) as opened:
            transposed = ImageOps.exif_transpose(opened)
            rgb_src = transposed.convert("RGB")
            clean_rgb = Image.new("RGB", rgb_src.size)
            clean_rgb.paste(rgb_src)
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise AppError(
            code="INVALID_PROVIDER_OUTPUT",
            message="Sanal giydirme sonucu işlenemedi.",
            status_code=502,
        ) from exc

    if max(clean_rgb.size) > settings.body_photo_max_dimension:
        clean_rgb.thumbnail(
            (settings.body_photo_max_dimension, settings.body_photo_max_dimension),
            Image.Resampling.LANCZOS,
        )

    validate_tryon_output_safety(clean_rgb)
    watermarked = _apply_visible_ai_watermark(clean_rgb)

    out_buf = io.BytesIO()
    watermarked.save(
        out_buf,
        format="WEBP",
        quality=88,
        method=4,
        xmp=_XMP_PACKET_BYTES,
    )
    return out_buf.getvalue()
