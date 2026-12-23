import asyncio
import json
import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, File, Request, Response, UploadFile, status
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, get_current_user
from app.core.config import settings
from app.core.errors import AppError
from app.core.request_id import get_request_id
from app.core.security import decrypt_phone, hmac_digest
from app.db.session import get_db_session
from app.models.auth import Consent, OtpChallenge, User
from app.models.body import BodyPhoto, BodyProfile
from app.models.fit import FitFeedback, FitReport
from app.models.wardrobe import SavedOutfit, WardrobeItem
from app.schemas.auth import (
    ConsentItem,
    ConsentListResponse,
    ConsentUpdateRequest,
    UserProfile,
)
from app.schemas.body import (
    BodyPhotoStatusResponse,
    BodyProfileResponse,
    BodyProfileUpsertRequest,
    PrivateObjectAccessResponse,
)
from app.services.audit import record_audit_event
from app.services.photo_pipeline import (
    PhotoQualityAnalyzer,
    get_photo_quality_analyzer,
    process_and_validate_body_photo,
)
from app.services.shape import BodyShapeType, classify_body_shape, get_body_shape_label_tr
from app.services.storage import (
    ObjectStorage,
    PhotoArtifactCache,
    generate_body_photo_object_key,
    get_object_storage,
    get_photo_cache,
    purge_user_photo_and_derivatives,
)

router = APIRouter(prefix="/api/v1/users", tags=["users"])


def _to_body_profile_response(profile: BodyProfile) -> BodyProfileResponse:
    shape_type: BodyShapeType = profile.body_shape_type  # type: ignore[assignment]
    return BodyProfileResponse(
        user_id=str(profile.user_id),
        height_cm=profile.height_cm,
        weight_kg=profile.weight_kg,
        chest_cm=profile.chest_cm,
        waist_cm=profile.waist_cm,
        hip_cm=profile.hip_cm,
        shoulder_cm=profile.shoulder_cm,
        inseam_cm=profile.inseam_cm,
        body_shape_type=shape_type,
        body_shape_label_tr=get_body_shape_label_tr(shape_type),
        units=profile.units,  # type: ignore[arg-type]
        updated_at=profile.updated_at,
    )


async def _has_active_photo_consent(session: AsyncSession, user_id: uuid.UUID) -> bool:
    stmt = (
        select(Consent.id)
        .where(
            Consent.user_id == user_id,
            Consent.type == "acik_riza_foto",
            Consent.revoked_at.is_(None),
        )
        .limit(1)
    )
    return (await session.execute(stmt)).scalar_one_or_none() is not None


@router.get("/me", response_model=UserProfile)
async def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> UserProfile:
    profile_row = (
        await session.execute(select(BodyProfile).where(BodyProfile.user_id == current_user.id))
    ).scalar_one_or_none()
    photo_exists = (
        await session.execute(
            select(BodyPhoto.id).where(BodyPhoto.user_id == current_user.id).limit(1)
        )
    ).scalar_one_or_none() is not None

    return UserProfile(
        id=str(current_user.id),
        first_name=current_user.first_name,
        last_name=current_user.last_name,
        email=current_user.email,
        birth_year=current_user.birth_year,
        is_adult_confirmed=current_user.is_adult_confirmed,
        phone_verified=current_user.phone_verified_at is not None,
        has_body_photo=photo_exists,
        body_profile=_to_body_profile_response(profile_row) if profile_row is not None else None,
    )


@router.get("/body-profile", response_model=BodyProfileResponse)
async def get_my_body_profile(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> BodyProfileResponse:
    profile = (
        await session.execute(select(BodyProfile).where(BodyProfile.user_id == current_user.id))
    ).scalar_one_or_none()
    if profile is None:
        raise AppError(
            code="BODY_PROFILE_NOT_FOUND",
            message="Kayıtlı ölçü profili bulunamadı.",
            status_code=404,
        )
    return _to_body_profile_response(profile)


@router.put("/body-profile", response_model=BodyProfileResponse)
async def upsert_my_body_profile(
    payload: BodyProfileUpsertRequest,
    request: Request,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> BodyProfileResponse:
    shape_type = classify_body_shape(
        chest_cm=payload.chest_cm,
        waist_cm=payload.waist_cm,
        hip_cm=payload.hip_cm,
        shoulder_cm=payload.shoulder_cm,
    )
    now = datetime.now(UTC)

    profile = (
        await session.execute(select(BodyProfile).where(BodyProfile.user_id == current_user.id))
    ).scalar_one_or_none()

    if profile is None:
        profile = BodyProfile(
            user_id=current_user.id,
            height_cm=payload.height_cm,
            weight_kg=payload.weight_kg,
            chest_cm=payload.chest_cm,
            waist_cm=payload.waist_cm,
            hip_cm=payload.hip_cm,
            shoulder_cm=payload.shoulder_cm,
            inseam_cm=payload.inseam_cm,
            body_shape_type=shape_type,
            units=payload.units,
            updated_at=now,
        )
        session.add(profile)
    else:
        profile.height_cm = payload.height_cm
        profile.weight_kg = payload.weight_kg
        profile.chest_cm = payload.chest_cm
        profile.waist_cm = payload.waist_cm
        profile.hip_cm = payload.hip_cm
        profile.shoulder_cm = payload.shoulder_cm
        profile.inseam_cm = payload.inseam_cm
        profile.body_shape_type = shape_type
        profile.units = payload.units
        profile.updated_at = now

    # Never log user measurements in audit metadata
    record_audit_event(
        session,
        event_type="body_profile_updated",
        user_id=current_user.id,
        client_ip=get_client_ip(request),
        request_id=get_request_id(request),
        metadata={"units": payload.units},
    )
    await session.commit()
    return _to_body_profile_response(profile)


@router.get("/body-photo", response_model=BodyPhotoStatusResponse)
async def get_my_body_photo_status(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    storage: Annotated[ObjectStorage, Depends(get_object_storage)],
    cache: Annotated[PhotoArtifactCache, Depends(get_photo_cache)],
) -> BodyPhotoStatusResponse:
    if not await _has_active_photo_consent(session, current_user.id):
        return BodyPhotoStatusResponse(has_photo=False, status="consent_required")

    photo = (
        await session.execute(select(BodyPhoto).where(BodyPhoto.user_id == current_user.id))
    ).scalar_one_or_none()
    if photo is None:
        return BodyPhotoStatusResponse(has_photo=False, status="none")

    cache_key = f"photo:{current_user.id}:presigned"
    cached_raw = await cache.get_entry(cache_key)
    if cached_raw:
        cached = json.loads(cached_raw)
        if cached.get("object_key") == photo.object_key:
            return BodyPhotoStatusResponse(
                has_photo=True,
                status="ready",
                object_key=photo.object_key,
                presigned_url=cached["presigned_url"],
                expires_in_seconds=cached["expires_in_seconds"],
                width=photo.width,
                height=photo.height,
                updated_at=photo.updated_at,
            )

    presigned_url, ttl = await storage.create_presigned_download_url(
        requesting_user_id=current_user.id,
        object_key=photo.object_key,
    )
    await cache.set_entry(
        cache_key,
        json.dumps(
            {
                "object_key": photo.object_key,
                "presigned_url": presigned_url,
                "expires_in_seconds": ttl,
            }
        ),
        ttl_seconds=max(60, ttl - 60),
    )
    return BodyPhotoStatusResponse(
        has_photo=True,
        status="ready",
        object_key=photo.object_key,
        presigned_url=presigned_url,
        expires_in_seconds=ttl,
        width=photo.width,
        height=photo.height,
        updated_at=photo.updated_at,
    )


@router.post(
    "/body-photo",
    response_model=BodyPhotoStatusResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_my_body_photo(
    request: Request,
    file: Annotated[UploadFile, File(...)],
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    storage: Annotated[ObjectStorage, Depends(get_object_storage)],
    cache: Annotated[PhotoArtifactCache, Depends(get_photo_cache)],
    analyzer: Annotated[PhotoQualityAnalyzer, Depends(get_photo_quality_analyzer)],
) -> BodyPhotoStatusResponse:
    if not await _has_active_photo_consent(session, current_user.id):
        raise AppError(
            code="PHOTO_CONSENT_REQUIRED",
            message="Tam boy fotoğraf yüklemek için KVKK açık rıza onayı gereklidir.",
            status_code=403,
        )

    raw_bytes = await file.read(settings.body_photo_max_bytes + 1)
    await file.close()

    processed = await asyncio.to_thread(
        process_and_validate_body_photo,
        raw_bytes,
        analyzer=analyzer,
    )

    # Purge any previous photo, VTON derivatives, and cache entries before storing replacement
    await purge_user_photo_and_derivatives(
        session,
        user_id=current_user.id,
        storage=storage,
        cache=cache,
    )

    object_key = generate_body_photo_object_key(current_user.id)
    await storage.put_private_object(
        object_key=object_key,
        data=processed.webp_bytes,
        content_type="image/webp",
    )

    now = datetime.now(UTC)
    photo_row = BodyPhoto(
        user_id=current_user.id,
        object_key=object_key,
        width=processed.width,
        height=processed.height,
        size_bytes=processed.size_bytes,
        content_type="image/webp",
        sha256=processed.sha256,
        created_at=now,
        updated_at=now,
    )
    session.add(photo_row)

    presigned_url, ttl = await storage.create_presigned_download_url(
        requesting_user_id=current_user.id,
        object_key=object_key,
    )
    await cache.set_entry(
        f"photo:{current_user.id}:presigned",
        json.dumps(
            {
                "object_key": object_key,
                "presigned_url": presigned_url,
                "expires_in_seconds": ttl,
            }
        ),
        ttl_seconds=max(60, ttl - 60),
    )

    record_audit_event(
        session,
        event_type="body_photo_uploaded",
        user_id=current_user.id,
        client_ip=get_client_ip(request),
        request_id=get_request_id(request),
    )
    await session.commit()

    return BodyPhotoStatusResponse(
        has_photo=True,
        status="ready",
        object_key=object_key,
        presigned_url=presigned_url,
        expires_in_seconds=ttl,
        width=processed.width,
        height=processed.height,
        updated_at=now,
    )


@router.delete("/body-photo", status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_body_photo(
    request: Request,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    storage: Annotated[ObjectStorage, Depends(get_object_storage)],
    cache: Annotated[PhotoArtifactCache, Depends(get_photo_cache)],
) -> Response:
    await purge_user_photo_and_derivatives(
        session,
        user_id=current_user.id,
        storage=storage,
        cache=cache,
    )
    record_audit_event(
        session,
        event_type="body_photo_deleted",
        user_id=current_user.id,
        client_ip=get_client_ip(request),
        request_id=get_request_id(request),
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/objects/{object_key:path}", response_model=PrivateObjectAccessResponse)
async def get_private_object_access(
    object_key: str,
    current_user: Annotated[User, Depends(get_current_user)],
    storage: Annotated[ObjectStorage, Depends(get_object_storage)],
) -> PrivateObjectAccessResponse:
    presigned_url, ttl = await storage.create_presigned_download_url(
        requesting_user_id=current_user.id,
        object_key=object_key,
    )
    return PrivateObjectAccessResponse(
        object_key=object_key,
        presigned_url=presigned_url,
        expires_in_seconds=ttl,
    )


@router.get("/me/consents", response_model=ConsentListResponse)
async def list_my_consents(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ConsentListResponse:
    stmt = (
        select(Consent)
        .where(Consent.user_id == current_user.id)
        .order_by(Consent.granted_at.desc())
    )
    rows = (await session.execute(stmt)).scalars().all()
    latest_by_type: dict[str, Consent] = {}
    for row in rows:
        if row.type not in latest_by_type:
            latest_by_type[row.type] = row

    items = [
        ConsentItem(
            type=c.type,  # type: ignore[arg-type]
            version=c.version,
            active=c.revoked_at is None,
            granted_at=c.granted_at,
            revoked_at=c.revoked_at,
        )
        for c in latest_by_type.values()
    ]
    return ConsentListResponse(consents=items)


@router.patch("/me/consents", response_model=ConsentItem)
async def update_my_consent(
    payload: ConsentUpdateRequest,
    request: Request,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    storage: Annotated[ObjectStorage, Depends(get_object_storage)],
    cache: Annotated[PhotoArtifactCache, Depends(get_photo_cache)],
) -> ConsentItem:
    if payload.type == "kvkk_aydinlatma" and not payload.granted:
        raise AppError(
            code="MANDATORY_CONSENT",
            message="KVKK Aydınlatma Metni geri alınamaz; bunun yerine hesabınızı silebilirsiniz.",
            status_code=400,
        )

    now = datetime.now(UTC)
    client_ip = get_client_ip(request)
    req_id = get_request_id(request)

    await session.execute(
        update(Consent)
        .where(
            Consent.user_id == current_user.id,
            Consent.type == payload.type,
            Consent.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )

    if payload.granted:
        new_consent = Consent(
            user_id=current_user.id,
            type=payload.type,
            version=payload.version,
            granted_at=now,
        )
        session.add(new_consent)
        record_audit_event(
            session,
            event_type="consent_granted",
            user_id=current_user.id,
            client_ip=client_ip,
            request_id=req_id,
            metadata={"consent_type": payload.type, "version": payload.version},
        )
        await session.commit()
        return ConsentItem(
            type=payload.type,
            version=payload.version,
            active=True,
            granted_at=now,
            revoked_at=None,
        )

    if payload.type == "acik_riza_foto":
        await purge_user_photo_and_derivatives(
            session,
            user_id=current_user.id,
            storage=storage,
            cache=cache,
        )

    record_audit_event(
        session,
        event_type="consent_revoked",
        user_id=current_user.id,
        client_ip=client_ip,
        request_id=req_id,
        metadata={"consent_type": payload.type, "version": payload.version},
    )
    await session.commit()
    return ConsentItem(
        type=payload.type,
        version=payload.version,
        active=False,
        granted_at=now,
        revoked_at=now,
    )


@router.delete("/me/data", status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_personal_data(
    request: Request,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    storage: Annotated[ObjectStorage, Depends(get_object_storage)],
    cache: Annotated[PhotoArtifactCache, Depends(get_photo_cache)],
) -> Response:
    now = datetime.now(UTC)
    current_user.phone_enc = None
    current_user.phone_hash = None
    current_user.phone_verified_at = None
    current_user.birth_year = None
    current_user.data_cleared_at = now

    await session.execute(delete(SavedOutfit).where(SavedOutfit.user_id == current_user.id))
    await session.execute(delete(WardrobeItem).where(WardrobeItem.user_id == current_user.id))
    await session.execute(delete(FitFeedback).where(FitFeedback.user_id == current_user.id))
    await session.execute(delete(FitReport).where(FitReport.user_id == current_user.id))
    await session.execute(delete(BodyProfile).where(BodyProfile.user_id == current_user.id))
    await purge_user_photo_and_derivatives(
        session,
        user_id=current_user.id,
        storage=storage,
        cache=cache,
    )

    await session.execute(
        update(Consent)
        .where(
            Consent.user_id == current_user.id,
            Consent.type != "kvkk_aydinlatma",
            Consent.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )
    record_audit_event(
        session,
        event_type="user_data_deleted",
        user_id=current_user.id,
        client_ip=get_client_ip(request),
        request_id=get_request_id(request),
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_account(
    request: Request,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    storage: Annotated[ObjectStorage, Depends(get_object_storage)],
    cache: Annotated[PhotoArtifactCache, Depends(get_photo_cache)],
) -> Response:
    user_id = current_user.id
    target_hashes = [hmac_digest("otp_target", current_user.email)]
    if current_user.phone_enc:
        decrypted_phone = decrypt_phone(current_user.phone_enc)
        target_hashes.append(hmac_digest("otp_target", decrypted_phone))

    await session.execute(delete(SavedOutfit).where(SavedOutfit.user_id == user_id))
    await session.execute(delete(WardrobeItem).where(WardrobeItem.user_id == user_id))
    await session.execute(delete(FitFeedback).where(FitFeedback.user_id == user_id))
    await session.execute(delete(FitReport).where(FitReport.user_id == user_id))
    await purge_user_photo_and_derivatives(
        session,
        user_id=user_id,
        storage=storage,
        cache=cache,
    )

    await session.execute(
        delete(OtpChallenge).where(OtpChallenge.target_hash.in_(target_hashes))
    )
    await session.delete(current_user)
    record_audit_event(
        session,
        event_type="account_deleted",
        user_id=user_id,
        client_ip=get_client_ip(request),
        request_id=get_request_id(request),
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
