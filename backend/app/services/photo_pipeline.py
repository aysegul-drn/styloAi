"""Secure body photo validation, EXIF stripping, resizing, and CPU quality/safety checks.

Security invariant: NEVER log image bytes, filenames, biometric landmarks, or user measurements.
"""

import hashlib
import io
from dataclasses import dataclass
from typing import Literal, Protocol

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import settings
from app.core.errors import AppError

Image.MAX_IMAGE_PIXELS = 25_000_000

AllowedMagicFormat = Literal["jpeg", "png", "webp"]

MIN_SOURCE_WIDTH = 300
MIN_SOURCE_HEIGHT = 450
LUMA_DARK_MIN = 35.0
LUMA_BRIGHT_MAX = 242.0
MIN_VERTICAL_BODY_SPAN = 0.55
NSFW_SKIN_RATIO_THRESHOLD = 0.65
MINOR_HEAD_TO_STATURE_MAX = 0.235


@dataclass(frozen=True)
class ProcessedBodyPhoto:
    webp_bytes: bytes
    width: int
    height: int
    size_bytes: int
    sha256: str


@dataclass(frozen=True)
class PoseSafetyObservation:
    person_count: int
    head_visible: bool
    shoulders_visible: bool
    hips_visible: bool
    ankles_visible: bool
    vertical_span_ratio: float
    upright_alignment_ok: bool
    nsfw_score: float
    minor_appearance_suspected: bool


class PhotoQualityAnalyzer(Protocol):
    def validate_image(self, rgb_image: Image.Image) -> None: ...


def detect_magic_image_format(raw: bytes) -> AllowedMagicFormat | None:
    """Inspect magic header bytes without trusting file extension or MIME header."""
    if len(raw) >= 3 and raw[:3] == b"\xff\xd8\xff":
        return "jpeg"
    if len(raw) >= 8 and raw[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "webp"
    return None


def evaluate_lighting(rgb_array: np.ndarray) -> None:
    """Verify balanced ambient illumination on CPU."""
    r = rgb_array[:, :, 0].astype(np.float32)
    g = rgb_array[:, :, 1].astype(np.float32)
    b = rgb_array[:, :, 2].astype(np.float32)
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    mean_luma = float(np.mean(luma))

    if mean_luma < LUMA_DARK_MIN:
        raise AppError(
            code="PHOTO_TOO_DARK",
            message="Fotoğraf çok karanlık. Lütfen aydınlık bir ortamda tekrar çekin.",
            status_code=422,
        )
    if mean_luma > LUMA_BRIGHT_MAX:
        raise AppError(
            code="PHOTO_OVEREXPOSED",
            message="Fotoğraf aşırı parlak. Lütfen ışığı arkanıza almadan tekrar çekin.",
            status_code=422,
        )


def evaluate_pose_and_safety(obs: PoseSafetyObservation) -> None:
    """Enforce single-person, full-body, pose, NSFW, and 18+ safety rules with Turkish messages."""
    if obs.nsfw_score >= NSFW_SKIN_RATIO_THRESHOLD:
        raise AppError(
            code="PHOTO_NSFW_REJECTED",
            message=(
                "Güvenlik politikamız gereği çıplaklık veya uygunsuz içerik barındıran "
                "fotoğraflar işlenemez."
            ),
            status_code=422,
        )
    if obs.minor_appearance_suspected:
        raise AppError(
            code="PHOTO_MINOR_REJECTED",
            message=(
                "Güvenlik politikamız gereği 18 yaş altı görünüm içeren fotoğraflar "
                "kabul edilememektedir."
            ),
            status_code=422,
        )
    if obs.person_count == 0:
        raise AppError(
            code="PHOTO_NO_PERSON",
            message=(
                "Fotoğrafta kişi tespit edilemedi. Lütfen kameranın karşısında "
                "tam boy görünecek şekilde durun."
            ),
            status_code=422,
        )
    if obs.person_count > 1:
        raise AppError(
            code="PHOTO_MULTIPLE_PERSONS",
            message=(
                "Fotoğrafta birden fazla kişi tespit edildi. Lütfen yalnızca kendinizin "
                "yer aldığı bir fotoğraf yükleyin."
            ),
            status_code=422,
        )
    full_body_ok = (
        obs.head_visible
        and obs.shoulders_visible
        and obs.hips_visible
        and obs.ankles_visible
        and obs.vertical_span_ratio >= MIN_VERTICAL_BODY_SPAN
    )
    if not full_body_ok:
        raise AppError(
            code="PHOTO_NOT_FULL_BODY",
            message=(
                "Tam boy görünüm tespit edilemedi. Lütfen başınızdan ayak bileklerinize "
                "kadar kadrajda olduğunuzdan emin olun."
            ),
            status_code=422,
        )
    if not obs.upright_alignment_ok:
        raise AppError(
            code="PHOTO_INVALID_POSE",
            message=(
                "Duruş analize uygun değil. Lütfen kameraya dönük, dik ve kollarınız "
                "yanlarda olacak şekilde durun."
            ),
            status_code=422,
        )


def _compute_skin_exposure_ratio(
    rgb_roi: np.ndarray,
    fg_mask_roi: np.ndarray | None = None,
) -> float:
    """Estimate bare-skin pixel ratio in YCbCr space within torso/pelvic region."""
    if rgb_roi.size == 0:
        return 0.0
    r = rgb_roi[:, :, 0].astype(np.float32)
    g = rgb_roi[:, :, 1].astype(np.float32)
    b = rgb_roi[:, :, 2].astype(np.float32)

    y = 0.299 * r + 0.587 * g + 0.114 * b
    cb = 128.0 - 0.168736 * r - 0.331264 * g + 0.5 * b
    cr = 128.0 + 0.5 * r - 0.418688 * g - 0.081312 * b

    skin_mask = (y > 50.0) & (cb >= 77.0) & (cb <= 127.0) & (cr >= 133.0) & (cr <= 173.0)
    if fg_mask_roi is not None:
        denom = int(np.count_nonzero(fg_mask_roi))
        if denom < 50:
            return 0.0
        return float(np.count_nonzero(skin_mask & fg_mask_roi)) / float(denom)
    return float(np.mean(skin_mask))


def _try_mediapipe_observation(rgb_array: np.ndarray) -> PoseSafetyObservation | None:
    """Run MediaPipe Pose + FaceDetection on CPU when mediapipe runtime is installed."""
    try:
        import mediapipe as mp  # type: ignore[import-not-found]
    except ImportError:
        return None

    solutions = getattr(mp, "solutions", None)
    if solutions is None or not hasattr(solutions, "pose"):
        return None

    person_count = 0
    if hasattr(solutions, "face_detection"):
        with solutions.face_detection.FaceDetection(
            model_selection=1,
            min_detection_confidence=0.55,
        ) as face_det:
            face_res = face_det.process(rgb_array)
            detections = getattr(face_res, "detections", None) or []
            if len(detections) > 1:
                return PoseSafetyObservation(
                    person_count=len(detections),
                    head_visible=True,
                    shoulders_visible=True,
                    hips_visible=True,
                    ankles_visible=True,
                    vertical_span_ratio=0.7,
                    upright_alignment_ok=True,
                    nsfw_score=0.0,
                    minor_appearance_suspected=False,
                )

    with solutions.pose.Pose(
        static_image_mode=True,
        model_complexity=1,
        enable_segmentation=False,
        min_detection_confidence=0.5,
    ) as pose:
        res = pose.process(rgb_array)
        if not res.pose_landmarks:
            return PoseSafetyObservation(
                person_count=0,
                head_visible=False,
                shoulders_visible=False,
                hips_visible=False,
                ankles_visible=False,
                vertical_span_ratio=0.0,
                upright_alignment_ok=False,
                nsfw_score=0.0,
                minor_appearance_suspected=False,
            )

        person_count = 1
        lm = res.pose_landmarks.landmark
        pl = solutions.pose.PoseLandmark

        nose = lm[pl.NOSE]
        l_sh, r_sh = lm[pl.LEFT_SHOULDER], lm[pl.RIGHT_SHOULDER]
        l_hip, r_hip = lm[pl.LEFT_HIP], lm[pl.RIGHT_HIP]
        l_ank, r_ank = lm[pl.LEFT_ANKLE], lm[pl.RIGHT_ANKLE]

        head_ok = nose.visibility >= 0.5 and 0.01 <= nose.y <= 0.30
        sh_ok = l_sh.visibility >= 0.5 and r_sh.visibility >= 0.5
        hip_ok = l_hip.visibility >= 0.5 and r_hip.visibility >= 0.5
        ank_y = (l_ank.y + r_ank.y) / 2.0
        ank_ok = (l_ank.visibility >= 0.45 or r_ank.visibility >= 0.45) and ank_y <= 0.99

        span = max(0.0, ank_y - nose.y)
        mid_sh_x = (l_sh.x + r_sh.x) / 2.0
        mid_sh_y = (l_sh.y + r_sh.y) / 2.0
        mid_hip_x = (l_hip.x + r_hip.x) / 2.0
        upright_ok = (
            abs(l_sh.y - r_sh.y) <= 0.12
            and abs(l_hip.y - r_hip.y) <= 0.12
            and abs(mid_sh_x - mid_hip_x) <= 0.14
        )

        h, w, _ = rgb_array.shape
        x1 = max(0, int(min(l_sh.x, r_sh.x, l_hip.x, r_hip.x) * w))
        x2 = min(w, int(max(l_sh.x, r_sh.x, l_hip.x, r_hip.x) * w))
        y1 = max(0, int(mid_sh_y * h))
        y2 = min(h, int(((l_hip.y + r_hip.y) / 2.0 + 0.08) * h))
        nsfw_score = _compute_skin_exposure_ratio(rgb_array[y1:y2, x1:x2])

        est_head_h = max(0.0, (mid_sh_y - nose.y) * 1.65)
        minor_suspected = span > 0.35 and (est_head_h / max(span, 1e-3)) > MINOR_HEAD_TO_STATURE_MAX

        return PoseSafetyObservation(
            person_count=person_count,
            head_visible=head_ok,
            shoulders_visible=sh_ok,
            hips_visible=hip_ok,
            ankles_visible=ank_ok,
            vertical_span_ratio=span,
            upright_alignment_ok=upright_ok,
            nsfw_score=nsfw_score,
            minor_appearance_suspected=minor_suspected,
        )


def _cpu_silhouette_observation(rgb_array: np.ndarray) -> PoseSafetyObservation:
    """Deterministic CPU silhouette, posture, and safety analyzer when MediaPipe wheel is absent."""
    h, w, _ = rgb_array.shape
    border_pixels = np.concatenate(
        [
            rgb_array[0:4, :, :].reshape(-1, 3),
            rgb_array[-4:, :, :].reshape(-1, 3),
            rgb_array[:, 0:4, :].reshape(-1, 3),
            rgb_array[:, -4:, :].reshape(-1, 3),
        ],
        axis=0,
    )
    bg_color = np.median(border_pixels.astype(np.float32), axis=0)
    diff = np.linalg.norm(rgb_array.astype(np.float32) - bg_color, axis=2)
    fg_mask = diff > 26.0

    fg_ratio = float(np.mean(fg_mask))
    if fg_ratio < 0.04:
        return PoseSafetyObservation(
            person_count=0,
            head_visible=False,
            shoulders_visible=False,
            hips_visible=False,
            ankles_visible=False,
            vertical_span_ratio=0.0,
            upright_alignment_ok=False,
            nsfw_score=0.0,
            minor_appearance_suspected=False,
        )

    # Count distinct vertical subject columns across central vertical band
    mid_band = fg_mask[int(h * 0.18) : int(h * 0.82), :]
    col_occupancy = np.mean(mid_band, axis=0) > 0.22
    min_person_width = max(8, int(w * 0.06))
    min_gap_width = max(6, int(w * 0.05))

    segments: list[tuple[int, int]] = []
    idx = 0
    while idx < w:
        if col_occupancy[idx]:
            start = idx
            while idx < w and col_occupancy[idx]:
                idx += 1
            if segments and (start - segments[-1][1]) < min_gap_width:
                segments[-1] = (segments[-1][0], idx)
            elif (idx - start) >= min_person_width:
                segments.append((start, idx))
        else:
            idx += 1

    person_count = len(segments)
    if person_count != 1:
        return PoseSafetyObservation(
            person_count=person_count,
            head_visible=False,
            shoulders_visible=False,
            hips_visible=False,
            ankles_visible=False,
            vertical_span_ratio=0.0,
            upright_alignment_ok=False,
            nsfw_score=0.0,
            minor_appearance_suspected=False,
        )

    row_counts = np.sum(fg_mask, axis=1)
    active_rows = np.where(row_counts >= max(4, int(w * 0.03)))[0]
    if active_rows.size == 0:
        return PoseSafetyObservation(0, False, False, False, False, 0.0, False, 0.0, False)

    top_y = float(active_rows[0]) / float(h)
    bottom_y = float(active_rows[-1]) / float(h)
    span = max(0.0, bottom_y - top_y)

    head_visible = 0.01 <= top_y <= 0.28
    ankles_visible = 0.72 <= bottom_y <= 0.995
    sh_y = int(h * (top_y + span * 0.24))
    hip_y = int(h * (top_y + span * 0.55))
    shoulders_visible = 0 <= sh_y < h and int(row_counts[sh_y]) >= max(8, int(w * 0.10))
    hips_visible = 0 <= hip_y < h and int(row_counts[hip_y]) >= max(8, int(w * 0.09))

    upper_xs = np.where(fg_mask[max(0, sh_y - 3) : min(h, sh_y + 4), :])[1]
    lower_xs = np.where(fg_mask[max(0, hip_y - 3) : min(h, hip_y + 4), :])[1]
    if upper_xs.size > 0 and lower_xs.size > 0:
        drift = abs(float(np.mean(upper_xs)) - float(np.mean(lower_xs))) / float(w)
        upright_ok = drift <= 0.14
    else:
        upright_ok = False

    # Torso & pelvic ROI skin-exposure check (NSFW nudity guard)
    seg_x1, seg_x2 = segments[0]
    t_y1 = max(0, int(h * (top_y + span * 0.22)))
    t_y2 = min(h, int(h * (top_y + span * 0.68)))
    nsfw_score = _compute_skin_exposure_ratio(
        rgb_array[t_y1:t_y2, seg_x1:seg_x2],
        fg_mask[t_y1:t_y2, seg_x1:seg_x2],
    )

    # Cranio-corporal proportion guard for minor appearance
    head_y1 = int(h * top_y)
    head_y2 = min(h, int(h * (top_y + span * 0.28)))
    head_widths = row_counts[head_y1:head_y2]
    minor_suspected = False
    if head_widths.size >= 8 and span >= MIN_VERTICAL_BODY_SPAN:
        neck_rel = int(np.argmin(head_widths[int(head_widths.size * 0.35) :])) + int(
            head_widths.size * 0.35
        )
        head_ratio = float(neck_rel) / max(1.0, float(active_rows[-1] - active_rows[0]))
        shoulder_width = float(row_counts[sh_y]) if 0 <= sh_y < h else 0.0
        head_max_width = float(np.max(head_widths[: max(2, neck_rel)]))
        if head_ratio > MINOR_HEAD_TO_STATURE_MAX and head_max_width >= shoulder_width * 0.82:
            minor_suspected = True

    return PoseSafetyObservation(
        person_count=1,
        head_visible=head_visible,
        shoulders_visible=shoulders_visible,
        hips_visible=hips_visible,
        ankles_visible=ankles_visible,
        vertical_span_ratio=span,
        upright_alignment_ok=upright_ok,
        nsfw_score=nsfw_score,
        minor_appearance_suspected=minor_suspected,
    )


class CpuMediaPipePhotoQualityAnalyzer:
    """CPU photo quality and safety analyzer using MediaPipe Pose with NumPy CPU fallback."""

    def validate_image(self, rgb_image: Image.Image) -> None:
        rgb_array = np.asarray(rgb_image, dtype=np.uint8)
        evaluate_lighting(rgb_array)
        observation = _try_mediapipe_observation(rgb_array)
        if observation is None:
            observation = _cpu_silhouette_observation(rgb_array)
        evaluate_pose_and_safety(observation)


_default_analyzer = CpuMediaPipePhotoQualityAnalyzer()


def get_photo_quality_analyzer() -> PhotoQualityAnalyzer:
    return _default_analyzer


def process_and_validate_body_photo(
    raw_bytes: bytes,
    *,
    analyzer: PhotoQualityAnalyzer,
    max_bytes: int | None = None,
    max_dimension: int | None = None,
) -> ProcessedBodyPhoto:
    """Validate size & magic bytes, orient & strip EXIF, resize <=1024px, run quality check."""
    limit_bytes = max_bytes if max_bytes is not None else settings.body_photo_max_bytes
    target_dim = max_dimension if max_dimension is not None else settings.body_photo_max_dimension

    if len(raw_bytes) == 0:
        raise AppError(
            code="EMPTY_PHOTO_FILE",
            message="Yüklenen fotoğraf dosyası boş.",
            status_code=400,
        )
    if len(raw_bytes) > limit_bytes:
        raise AppError(
            code="PHOTO_TOO_LARGE",
            message="Fotoğraf boyutu en fazla 10 MB olabilir.",
            status_code=413,
        )

    magic_fmt = detect_magic_image_format(raw_bytes)
    if magic_fmt is None:
        raise AppError(
            code="UNSUPPORTED_IMAGE_FORMAT",
            message=(
                "Desteklenmeyen dosya biçimi. Lütfen yalnızca gerçek JPEG, PNG veya WEBP "
                "fotoğrafı yükleyin."
            ),
            status_code=415,
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as opened:
            opened.load()
            transposed = ImageOps.exif_transpose(opened)
            if transposed.width < MIN_SOURCE_WIDTH or transposed.height < MIN_SOURCE_HEIGHT:
                raise AppError(
                    code="PHOTO_LOW_RESOLUTION",
                    message=(
                        "Fotoğraf çözünürlüğü tam boy analizi için yetersiz. "
                        "Lütfen daha net bir fotoğraf yükleyin."
                    ),
                    status_code=422,
                )
            if transposed.mode in ("RGBA", "LA") or (
                transposed.mode == "P" and "transparency" in transposed.info
            ):
                rgba = transposed.convert("RGBA")
                canvas = Image.new("RGB", rgba.size, (245, 245, 245))
                canvas.paste(rgba, mask=rgba.split()[3])
                rgb_source = canvas
            else:
                rgb_source = transposed.convert("RGB")
    except AppError:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise AppError(
            code="CORRUPTED_IMAGE_FILE",
            message="Görsel dosyası okunamadı veya bozuk.",
            status_code=400,
        ) from exc

    longest = max(rgb_source.width, rgb_source.height)
    if longest > target_dim:
        scale = float(target_dim) / float(longest)
        new_w = max(1, round(rgb_source.width * scale))
        new_h = max(1, round(rgb_source.height * scale))
        resized = rgb_source.resize((new_w, new_h), Image.Resampling.LANCZOS)
    else:
        resized = rgb_source

    # Construct metadata-free pixel-only RGB image (100% EXIF/XMP/ICC stripped)
    clean_rgb = Image.frombytes("RGB", resized.size, resized.tobytes())

    # Run CPU quality, pose, and safety checks before persisting
    analyzer.validate_image(clean_rgb)

    out_buf = io.BytesIO()
    clean_rgb.save(out_buf, format="WEBP", quality=86, method=4)
    webp_bytes = out_buf.getvalue()
    digest = hashlib.sha256(webp_bytes).hexdigest()

    return ProcessedBodyPhoto(
        webp_bytes=webp_bytes,
        width=clean_rgb.width,
        height=clean_rgb.height,
        size_bytes=len(webp_bytes),
        sha256=digest,
    )
