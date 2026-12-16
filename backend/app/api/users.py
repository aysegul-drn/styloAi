from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, get_current_user
from app.core.errors import AppError
from app.core.request_id import get_request_id
from app.core.security import decrypt_phone, hmac_digest
from app.db.session import get_db_session
from app.models.auth import Consent, OtpChallenge, User
from app.schemas.auth import (
    ConsentItem,
    ConsentListResponse,
    ConsentUpdateRequest,
    UserProfile,
)
from app.services.audit import record_audit_event

router = APIRouter(prefix="/api/v1/users", tags=["users"])


@router.get("/me", response_model=UserProfile)
async def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> UserProfile:
    return UserProfile(
        id=str(current_user.id),
        first_name=current_user.first_name,
        last_name=current_user.last_name,
        email=current_user.email,
        birth_year=current_user.birth_year,
        is_adult_confirmed=current_user.is_adult_confirmed,
        phone_verified=current_user.phone_verified_at is not None,
        measurements=None,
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
) -> Response:
    now = datetime.now(UTC)
    current_user.phone_enc = None
    current_user.phone_hash = None
    current_user.phone_verified_at = None
    current_user.birth_year = None
    current_user.data_cleared_at = now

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
) -> Response:
    user_id = current_user.id
    target_hashes = [hmac_digest("otp_target", current_user.email)]
    if current_user.phone_enc:
        decrypted_phone = decrypt_phone(current_user.phone_enc)
        target_hashes.append(hmac_digest("otp_target", decrypted_phone))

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
