import io
import json
import re
from collections.abc import AsyncGenerator
from datetime import UTC, datetime, timedelta

import pytest
from httpx import ASGITransport, AsyncClient
from PIL import Image, ImageDraw
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.session import get_db_session
from app.main import create_app
from app.models.auth import AuditLog, User
from app.models.body import BodyPhoto
from app.services.notifications import (
    ConsoleSmsProvider,
    EmailNotifier,
    get_email_notifier,
    get_sms_provider,
)
from app.services.photo_pipeline import (
    PoseSafetyObservation,
    evaluate_pose_and_safety,
)
from app.services.rate_limit import InMemoryRateLimiter, get_rate_limiter
from app.services.retention import purge_inactive_user_photos
from app.services.shape import classify_body_shape, get_body_shape_label_tr
from app.services.storage import (
    EncryptedMemoryObjectStorage,
    InMemoryPhotoArtifactCache,
    get_object_storage,
    get_photo_cache,
)


class Faz2TestContext:
    def __init__(
        self,
        client: AsyncClient,
        session_factory: async_sessionmaker[AsyncSession],
        storage: EncryptedMemoryObjectStorage,
        cache: InMemoryPhotoArtifactCache,
    ) -> None:
        self.client = client
        self.session_factory = session_factory
        self.storage = storage
        self.cache = cache


@pytest.fixture
async def ctx() -> AsyncGenerator[Faz2TestContext, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    limiter = InMemoryRateLimiter()
    sms = ConsoleSmsProvider()
    email_notifier = EmailNotifier()
    storage = EncryptedMemoryObjectStorage(bucket_name="styloai-private")
    cache = InMemoryPhotoArtifactCache()

    app = create_app()

    async def _override_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = _override_db
    app.dependency_overrides[get_rate_limiter] = lambda: limiter
    app.dependency_overrides[get_sms_provider] = lambda: sms
    app.dependency_overrides[get_email_notifier] = lambda: email_notifier
    app.dependency_overrides[get_object_storage] = lambda: storage
    app.dependency_overrides[get_photo_cache] = lambda: cache

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield Faz2TestContext(
            client=client,
            session_factory=session_factory,
            storage=storage,
            cache=cache,
        )

    await engine.dispose()


async def _register_and_get_token(
    client: AsyncClient,
    *,
    email: str,
    phone: str,
    photo_consent: bool = True,
) -> str:
    res = await client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Zeynep",
            "last_name": "Kaya",
            "email": email,
            "phone": phone,
            "password": "GucluSifre#2026",
            "birth_year": 1996,
            "is_adult_confirmed": True,
            "device_id": "pixel-9",
            "consents": [
                {"type": "kvkk_aydinlatma", "version": "v1.0", "granted": True},
                {"type": "acik_riza_foto", "version": "v1.0", "granted": photo_consent},
                {"type": "yurtdisi_aktarim_ai", "version": "v1.0", "granted": False},
                {"type": "pazarlama", "version": "v1.0", "granted": False},
            ],
        },
    )
    assert res.status_code == 201
    return str(res.json()["access_token"])


def _draw_clothed_full_body_silhouette(
    *,
    width: int = 1200,
    height: int = 1800,
    bg_rgb: tuple[int, int, int] = (232, 234, 238),
    torso_rgb: tuple[int, int, int] = (38, 65, 112),
    legs_rgb: tuple[int, int, int] = (45, 48, 56),
    second_person: bool = False,
    cropped_feet: bool = False,
    slanted_pose: bool = False,
    with_gps_exif: bool = False,
    fmt: str = "JPEG",
) -> bytes:
    img = Image.new("RGB", (width, height), bg_rgb)
    draw = ImageDraw.Draw(img)

    def _paint_person(cx: int, tilt_px: int = 0) -> None:
        # Head
        head_r = int(width * 0.055)
        head_cy = int(height * 0.13)
        draw.ellipse(
            (cx - head_r, head_cy - head_r, cx + head_r, head_cy + head_r),
            fill=(214, 162, 134),
        )
        # Neck
        draw.rectangle(
            (cx - int(width * 0.02), head_cy + head_r, cx + int(width * 0.02), int(height * 0.21)),
            fill=(214, 162, 134),
        )
        # Clothed shoulders & torso
        sh_half = int(width * 0.13)
        hip_cx = cx + tilt_px
        hip_half = int(width * 0.105)
        draw.polygon(
            [
                (cx - sh_half, int(height * 0.21)),
                (cx + sh_half, int(height * 0.21)),
                (hip_cx + hip_half, int(height * 0.54)),
                (hip_cx - hip_half, int(height * 0.54)),
            ],
            fill=torso_rgb,
        )
        # Clothed legs down to ankles (or cropped mid-thigh if cropped_feet=True)
        leg_bottom = int(height * 0.60) if cropped_feet else int(height * 0.90)
        leg_w = int(width * 0.045)
        gap = int(width * 0.015)
        draw.rectangle(
            (hip_cx - gap - leg_w, int(height * 0.54), hip_cx - gap, leg_bottom),
            fill=legs_rgb,
        )
        draw.rectangle(
            (hip_cx + gap, int(height * 0.54), hip_cx + gap + leg_w, leg_bottom),
            fill=legs_rgb,
        )

    if second_person:
        _paint_person(int(width * 0.30))
        _paint_person(int(width * 0.72))
    else:
        _paint_person(int(width * 0.50), tilt_px=int(width * 0.24) if slanted_pose else 0)

    buf = io.BytesIO()
    if with_gps_exif and fmt == "JPEG":
        exif = Image.Exif()
        exif[0x010F] = "PixelTestCamera"
        exif[0x0112] = 1
        exif[0x8825] = {
            1: "N",
            2: (41.0, 0.0, 28.0),
            3: "E",
            4: (28.0, 58.0, 42.0),
            27: b"FAKE_GPS_IFD_SENSITIVE_COORDS",
        }
        img.save(buf, format="JPEG", quality=92, exif=exif.tobytes())
    else:
        img.save(buf, format=fmt, quality=90)
    return buf.getvalue()


def test_pure_body_shape_classification_all_five_shapes() -> None:
    # 1. Hourglass (Kum Saati)
    shape_hg = classify_body_shape(chest_cm=92.0, waist_cm=66.0, hip_cm=94.0)
    assert shape_hg == "hourglass"
    assert get_body_shape_label_tr(shape_hg) == "Kum Saati"

    # 2. Pear (Armut)
    shape_pear = classify_body_shape(chest_cm=84.0, waist_cm=68.0, hip_cm=100.0)
    assert shape_pear == "pear"
    assert get_body_shape_label_tr(shape_pear) == "Armut"

    # 3. Apple (Elma)
    shape_apple = classify_body_shape(chest_cm=100.0, waist_cm=96.0, hip_cm=95.0)
    assert shape_apple == "apple"
    assert get_body_shape_label_tr(shape_apple) == "Elma"

    # 4. Rectangle (Dikdörtgen)
    shape_rect = classify_body_shape(chest_cm=90.0, waist_cm=76.0, hip_cm=92.0)
    assert shape_rect == "rectangle"
    assert get_body_shape_label_tr(shape_rect) == "Dikdörtgen"

    # 5. Inverted Triangle (Ters Üçgen) - via chest and via broad shoulder_cm
    shape_inv_chest = classify_body_shape(chest_cm=106.0, waist_cm=80.0, hip_cm=91.0)
    assert shape_inv_chest == "inverted_triangle"
    shape_inv_shoulder = classify_body_shape(
        chest_cm=93.0,
        waist_cm=76.0,
        hip_cm=90.0,
        shoulder_cm=47.0,
    )
    assert shape_inv_shoulder == "inverted_triangle"
    assert get_body_shape_label_tr(shape_inv_shoulder) == "Ters Üçgen"

    with pytest.raises(ValueError):
        classify_body_shape(chest_cm=0, waist_cm=70, hip_cm=90)


async def test_put_and_get_body_profile_validation_and_zero_pii_audit(
    ctx: Faz2TestContext,
) -> None:
    token = await _register_and_get_token(
        ctx.client,
        email="profil@example.com",
        phone="+905551110011",
    )
    headers = {"Authorization": f"Bearer {token}"}

    not_found = await ctx.client.get("/api/v1/users/body-profile", headers=headers)
    assert not_found.status_code == 404
    assert not_found.json()["error"]["code"] == "BODY_PROFILE_NOT_FOUND"

    # Out-of-range height (<120 cm) rejected with 422
    bad_res = await ctx.client.put(
        "/api/v1/users/body-profile",
        headers=headers,
        json={
            "height_cm": 105.0,
            "weight_kg": 60.0,
            "chest_cm": 90.0,
            "waist_cm": 66.0,
            "hip_cm": 92.0,
            "units": "cm",
        },
    )
    assert bad_res.status_code == 422
    assert bad_res.json()["error"]["code"] == "VALIDATION_ERROR"

    # Valid Hourglass upsert
    put_res = await ctx.client.put(
        "/api/v1/users/body-profile",
        headers=headers,
        json={
            "height_cm": 168.5,
            "weight_kg": 59.4,
            "chest_cm": 91.0,
            "waist_cm": 65.0,
            "hip_cm": 93.0,
            "shoulder_cm": 39.5,
            "inseam_cm": 77.0,
            "units": "cm",
        },
    )
    assert put_res.status_code == 200
    body = put_res.json()
    assert body["body_shape_type"] == "hourglass"
    assert body["body_shape_label_tr"] == "Kum Saati"
    assert body["units"] == "cm"

    # Reflected on GET /body-profile and GET /me
    get_res = await ctx.client.get("/api/v1/users/body-profile", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["inseam_cm"] == 77.0

    me_res = await ctx.client.get("/api/v1/users/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["body_profile"]["body_shape_type"] == "hourglass"

    # Audit log must never contain user measurements
    async with ctx.session_factory() as session:
        audits = (await session.execute(select(AuditLog))).scalars().all()
        dumped = json.dumps([a.metadata_json for a in audits])
        assert "168.5" not in dumped
        assert "59.4" not in dumped
        assert "65.0" not in dumped


async def test_photo_upload_consent_magic_bytes_size_exif_strip_resize_sse_and_403_access(
    ctx: Faz2TestContext,
) -> None:
    # User without acik_riza_foto -> 403
    no_consent_token = await _register_and_get_token(
        ctx.client,
        email="noriza@example.com",
        phone="+905551110022",
        photo_consent=False,
    )
    valid_jpeg = _draw_clothed_full_body_silhouette(with_gps_exif=True)
    forbidden_upload = await ctx.client.post(
        "/api/v1/users/body-photo",
        headers={"Authorization": f"Bearer {no_consent_token}"},
        files={"file": ("body.jpg", valid_jpeg, "image/jpeg")},
    )
    assert forbidden_upload.status_code == 403
    assert forbidden_upload.json()["error"]["code"] == "PHOTO_CONSENT_REQUIRED"

    # User A with acik_riza_foto
    token_a = await _register_and_get_token(
        ctx.client,
        email="usera@example.com",
        phone="+905551110033",
        photo_consent=True,
    )
    headers_a = {"Authorization": f"Bearer {token_a}"}

    # 1. Magic-byte spoofing (.jpg extension with PDF/executable magic bytes) -> 415
    spoofed = await ctx.client.post(
        "/api/v1/users/body-photo",
        headers=headers_a,
        files={"file": ("innocent.jpg", b"%PDF-1.7 fake jpeg content", "image/jpeg")},
    )
    assert spoofed.status_code == 415
    assert spoofed.json()["error"]["code"] == "UNSUPPORTED_IMAGE_FORMAT"

    # 2. >10 MB payload -> 413
    oversized = b"\xff\xd8\xff" + (b"\x00" * (10 * 1024 * 1024 + 32))
    too_large = await ctx.client.post(
        "/api/v1/users/body-photo",
        headers=headers_a,
        files={"file": ("huge.jpg", oversized, "image/jpeg")},
    )
    assert too_large.status_code == 413
    assert too_large.json()["error"]["code"] == "PHOTO_TOO_LARGE"

    # 3. Valid 1200x1800 JPEG with sensitive GPS EXIF and deceptive .bin filename -> 201
    upload_res = await ctx.client.post(
        "/api/v1/users/body-photo",
        headers=headers_a,
        files={"file": ("camera_capture.bin", valid_jpeg, "application/octet-stream")},
    )
    assert upload_res.status_code == 201
    photo_data = upload_res.json()
    assert photo_data["has_photo"] is True
    assert photo_data["status"] == "ready"
    assert photo_data["expires_in_seconds"] == 900
    assert photo_data["height"] == 1024
    assert photo_data["width"] == 683

    object_key = photo_data["object_key"]
    assert re.match(r"^u/[0-9a-f\-]{36}/[0-9a-f]{32}\.webp$", object_key)
    assert "X-Amz-Expires=900" in photo_data["presigned_url"]

    # Verify encrypted at rest (SSE) & zero EXIF in decrypted WebP
    me_a = (await ctx.client.get("/api/v1/users/me", headers=headers_a)).json()
    import uuid as _uuid

    user_a_uuid = _uuid.UUID(me_a["id"])
    raw_blob = ctx.storage.get_raw_encrypted_blob(object_key)
    assert raw_blob is not None
    assert raw_blob.sse_algorithm.startswith("AES256")
    assert raw_blob.ciphertext[:4] != b"RIFF"

    decrypted_webp = ctx.storage.read_decrypted_for_owner(user_a_uuid, object_key)
    assert decrypted_webp[:4] == b"RIFF" and decrypted_webp[8:12] == b"WEBP"
    assert b"FAKE_GPS_IFD_SENSITIVE_COORDS" not in decrypted_webp
    assert b"PixelTestCamera" not in decrypted_webp
    with Image.open(io.BytesIO(decrypted_webp)) as stored_img:
        assert max(stored_img.size) == 1024
        assert len(stored_img.getexif()) == 0
        assert "exif" not in stored_img.info

    # 4. Cross-user object access test -> 403!
    token_b = await _register_and_get_token(
        ctx.client,
        email="userb@example.com",
        phone="+905551110044",
        photo_consent=True,
    )
    headers_b = {"Authorization": f"Bearer {token_b}"}

    own_access = await ctx.client.get(f"/api/v1/users/objects/{object_key}", headers=headers_a)
    assert own_access.status_code == 200
    assert own_access.json()["expires_in_seconds"] == 900

    cross_access = await ctx.client.get(f"/api/v1/users/objects/{object_key}", headers=headers_b)
    assert cross_access.status_code == 403
    assert cross_access.json()["error"]["code"] == "FORBIDDEN_OBJECT_ACCESS"


async def test_photo_quality_and_safety_rejections_return_clear_turkish_reasons(
    ctx: Faz2TestContext,
) -> None:
    token = await _register_and_get_token(
        ctx.client,
        email="kalite@example.com",
        phone="+905551110055",
    )
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Too dark
    dark_img = _draw_clothed_full_body_silhouette(
        bg_rgb=(10, 10, 12),
        torso_rgb=(15, 15, 18),
        legs_rgb=(12, 12, 14),
    )
    r_dark = await ctx.client.post(
        "/api/v1/users/body-photo",
        headers=headers,
        files={"file": ("dark.jpg", dark_img, "image/jpeg")},
    )
    assert r_dark.status_code == 422
    assert r_dark.json()["error"]["code"] == "PHOTO_TOO_DARK"
    assert "karanlık" in r_dark.json()["error"]["message"].lower()

    # 2. Multiple persons
    two_people = _draw_clothed_full_body_silhouette(second_person=True)
    r_multi = await ctx.client.post(
        "/api/v1/users/body-photo",
        headers=headers,
        files={"file": ("multi.jpg", two_people, "image/jpeg")},
    )
    assert r_multi.status_code == 422
    assert r_multi.json()["error"]["code"] == "PHOTO_MULTIPLE_PERSONS"
    assert "birden fazla" in r_multi.json()["error"]["message"].lower()

    # 3. Cropped (not full body)
    cropped = _draw_clothed_full_body_silhouette(cropped_feet=True)
    r_crop = await ctx.client.post(
        "/api/v1/users/body-photo",
        headers=headers,
        files={"file": ("crop.jpg", cropped, "image/jpeg")},
    )
    assert r_crop.status_code == 422
    assert r_crop.json()["error"]["code"] == "PHOTO_NOT_FULL_BODY"
    assert "tam boy" in r_crop.json()["error"]["message"].lower()

    # 4. Bad / slanted posture
    slanted = _draw_clothed_full_body_silhouette(slanted_pose=True)
    r_pose = await ctx.client.post(
        "/api/v1/users/body-photo",
        headers=headers,
        files={"file": ("pose.jpg", slanted, "image/jpeg")},
    )
    assert r_pose.status_code == 422
    assert r_pose.json()["error"]["code"] == "PHOTO_INVALID_POSE"

    # 5. NSFW bare-skin torso/pelvic exposure
    nsfw_like = _draw_clothed_full_body_silhouette(
        torso_rgb=(214, 162, 134),
        legs_rgb=(214, 162, 134),
    )
    r_nsfw = await ctx.client.post(
        "/api/v1/users/body-photo",
        headers=headers,
        files={"file": ("nsfw.jpg", nsfw_like, "image/jpeg")},
    )
    assert r_nsfw.status_code == 422
    assert r_nsfw.json()["error"]["code"] == "PHOTO_NSFW_REJECTED"

    # 6. Minor appearance safety rule check
    with pytest.raises( Exception ) as minor_exc:
        evaluate_pose_and_safety(
            PoseSafetyObservation(
                person_count=1,
                head_visible=True,
                shoulders_visible=True,
                hips_visible=True,
                ankles_visible=True,
                vertical_span_ratio=0.68,
                upright_alignment_ok=True,
                nsfw_score=0.05,
                minor_appearance_suspected=True,
            )
        )
    assert getattr(minor_exc.value, "code", "") == "PHOTO_MINOR_REJECTED"


async def test_delete_body_photo_clears_bucket_cache_and_vton_derivatives(
    ctx: Faz2TestContext,
) -> None:
    token = await _register_and_get_token(
        ctx.client,
        email="silme@example.com",
        phone="+905551110066",
    )
    headers = {"Authorization": f"Bearer {token}"}

    upload_res = await ctx.client.post(
        "/api/v1/users/body-photo",
        headers=headers,
        files={"file": ("body.png", _draw_clothed_full_body_silhouette(fmt="PNG"), "image/png")},
    )
    assert upload_res.status_code == 201
    object_key = upload_res.json()["object_key"]

    me_res = await ctx.client.get("/api/v1/users/me", headers=headers)
    user_id_str = me_res.json()["id"]

    # Seed VTON derivative in private bucket & VTON cache entry for this user
    vton_key = f"u/{user_id_str}/vton/tryon_result_01.webp"
    await ctx.storage.put_private_object(object_key=vton_key, data=b"WEBP_DERIVATIVE")
    await ctx.cache.set_entry(f"vton:{user_id_str}:job_01", "cached_url", ttl_seconds=600)

    assert await ctx.storage.object_exists(object_key) is True
    assert await ctx.storage.object_exists(vton_key) is True
    assert await ctx.cache.get_entry(f"vton:{user_id_str}:job_01") == "cached_url"

    # DELETE /api/v1/users/body-photo
    del_res = await ctx.client.delete("/api/v1/users/body-photo", headers=headers)
    assert del_res.status_code == 204

    assert await ctx.storage.object_exists(object_key) is False
    assert await ctx.storage.object_exists(vton_key) is False
    assert await ctx.cache.get_entry(f"photo:{user_id_str}:presigned") is None
    assert await ctx.cache.get_entry(f"vton:{user_id_str}:job_01") is None

    status_after = await ctx.client.get("/api/v1/users/body-photo", headers=headers)
    assert status_after.status_code == 200
    assert status_after.json()["has_photo"] is False
    assert status_after.json()["status"] == "none"


async def test_12_month_inactivity_retention_purges_only_stale_photos(
    ctx: Faz2TestContext,
) -> None:
    stale_token = await _register_and_get_token(
        ctx.client,
        email="eski@example.com",
        phone="+905551110077",
    )
    active_token = await _register_and_get_token(
        ctx.client,
        email="aktif@example.com",
        phone="+905551110088",
    )

    valid_webp = _draw_clothed_full_body_silhouette(fmt="WEBP")
    stale_up = await ctx.client.post(
        "/api/v1/users/body-photo",
        headers={"Authorization": f"Bearer {stale_token}"},
        files={"file": ("p1.webp", valid_webp, "image/webp")},
    )
    active_up = await ctx.client.post(
        "/api/v1/users/body-photo",
        headers={"Authorization": f"Bearer {active_token}"},
        files={"file": ("p2.webp", valid_webp, "image/webp")},
    )
    stale_key = stale_up.json()["object_key"]
    active_key = active_up.json()["object_key"]

    now = datetime.now(UTC)
    async with ctx.session_factory() as session:
        stale_user = (
            await session.execute(select(User).where(User.email == "eski@example.com"))
        ).scalar_one()
        stale_user.last_login_at = now - timedelta(days=370)
        await session.commit()

        purged_count = await purge_inactive_user_photos(
            session,
            storage=ctx.storage,
            cache=ctx.cache,
            now=now,
        )
        assert purged_count == 1

        remaining_photos = (await session.execute(select(BodyPhoto))).scalars().all()
        assert len(remaining_photos) == 1
        assert remaining_photos[0].object_key == active_key

    assert await ctx.storage.object_exists(stale_key) is False
    assert await ctx.storage.object_exists(active_key) is True
