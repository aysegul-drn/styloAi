import hmac
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, get_current_user
from app.core.config import settings
from app.core.errors import AppError
from app.core.request_id import get_request_id
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    as_utc,
    create_access_token,
    create_refresh_token,
    decode_jwt_token,
    encrypt_phone,
    hash_password,
    hmac_digest,
    normalize_email,
    normalize_otp_target,
    normalize_phone,
    validate_password_strength,
    verify_password,
)
from app.db.session import get_db_session
from app.models.auth import Consent, OtpChallenge, RefreshToken, User
from app.schemas.auth import (
    AuthLoginRequest,
    AuthRefreshRequest,
    AuthRegisterRequest,
    AuthTokenResponse,
    GenericMessageResponse,
    OtpSendRequest,
    OtpVerifyRequest,
    PasswordForgotRequest,
    PasswordResetRequest,
)
from app.services.audit import record_audit_event
from app.services.notifications import (
    EmailNotifier,
    SmsProvider,
    get_email_notifier,
    get_sms_provider,
)
from app.services.rate_limit import RateLimiter, get_rate_limiter

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

UNIFORM_LOGIN_ERROR_MESSAGE = "E-posta veya şifre hatalı ya da hesap geçici olarak kısıtlandı."
UNIFORM_OTP_SEND_MESSAGE = "Bilgiler eşleşiyorsa doğrulama kodu gönderildi."
UNIFORM_FORGOT_MESSAGE = "Hesap mevcutsa şifre sıfırlama kodu gönderildi."


def _issue_session_tokens(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    device_id: str,
    family_id: uuid.UUID | None = None,
) -> AuthTokenResponse:
    fam_id = family_id or uuid.uuid4()
    access_token, expires_in = create_access_token(user_id)
    refresh_jwt, jti, refresh_expires_at = create_refresh_token(user_id, fam_id)
    session.add(
        RefreshToken(
            jti=jti,
            user_id=user_id,
            device_id=device_id,
            family_id=fam_id,
            expires_at=refresh_expires_at,
        )
    )
    return AuthTokenResponse(
        access_token=access_token,
        refresh_token=refresh_jwt,
        token_type="bearer",
        expires_in=expires_in,
    )


async def _create_otp_challenge(
    session: AsyncSession,
    *,
    target_hash: str,
    purpose: str,
) -> str:
    now = datetime.now(UTC)
    await session.execute(
        update(OtpChallenge)
        .where(
            OtpChallenge.target_hash == target_hash,
            OtpChallenge.purpose == purpose,
            OtpChallenge.consumed_at.is_(None),
        )
        .values(consumed_at=now)
    )
    code = f"{secrets.randbelow(1_000_000):06d}"
    code_hash = hmac_digest("otp_code", f"{target_hash}:{purpose}:{code}")
    session.add(
        OtpChallenge(
            target_hash=target_hash,
            purpose=purpose,
            code_hash=code_hash,
            attempts=0,
            max_attempts=settings.otp_max_attempts,
            expires_at=now + timedelta(seconds=settings.otp_expire_seconds),
        )
    )
    return code


async def _verify_otp_challenge(
    session: AsyncSession,
    *,
    target_hash: str,
    purpose: str,
    code: str,
    client_ip: str,
    request_id: str,
) -> None:
    now = datetime.now(UTC)
    stmt = (
        select(OtpChallenge)
        .where(
            OtpChallenge.target_hash == target_hash,
            OtpChallenge.purpose == purpose,
            OtpChallenge.consumed_at.is_(None),
        )
        .order_by(OtpChallenge.created_at.desc())
        .limit(1)
    )
    result = await session.execute(stmt)
    challenge = result.scalar_one_or_none()

    if (
        challenge is None
        or as_utc(challenge.expires_at) <= now
        or challenge.attempts >= challenge.max_attempts
    ):
        record_audit_event(
            session,
            event_type="otp_failed",
            client_ip=client_ip,
            request_id=request_id,
            metadata={"purpose": purpose, "reason": "missing_or_expired"},
        )
        await session.commit()
        raise AppError(
            code="INVALID_OTP",
            message="Doğrulama kodu geçersiz veya süresi dolmuş.",
            status_code=400,
        )

    expected_hash = hmac_digest("otp_code", f"{target_hash}:{purpose}:{code}")
    if not hmac.compare_digest(challenge.code_hash, expected_hash):
        challenge.attempts += 1
        if challenge.attempts >= challenge.max_attempts:
            challenge.consumed_at = now
        record_audit_event(
            session,
            event_type="otp_failed",
            client_ip=client_ip,
            request_id=request_id,
            metadata={"purpose": purpose, "attempts": challenge.attempts},
        )
        await session.commit()
        raise AppError(
            code="INVALID_OTP",
            message="Doğrulama kodu geçersiz veya süresi dolmuş.",
            status_code=400,
        )

    challenge.consumed_at = now


@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_user(
    payload: AuthRegisterRequest,
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AuthTokenResponse:
    validate_password_strength(payload.password)

    if not payload.is_adult_confirmed:
        raise AppError(
            code="ADULT_CONFIRMATION_REQUIRED",
            message="Kayıt olabilmek için 18 yaşından büyük olduğunuzu onaylamalısınız.",
            status_code=422,
        )
    current_year = datetime.now(UTC).year
    if payload.birth_year is not None and (current_year - payload.birth_year) < 18:
        raise AppError(
            code="UNDERAGE_NOT_ALLOWED",
            message="StyloAI yalnızca 18 yaş ve üzeri kullanıcılar içindir.",
            status_code=422,
        )

    kvkk_granted = any(
        c.type == "kvkk_aydinlatma" and c.granted for c in payload.consents
    )
    if not kvkk_granted:
        raise AppError(
            code="KVKK_CONSENT_REQUIRED",
            message="KVKK Aydınlatma Metni onayı zorunludur.",
            status_code=422,
        )

    email = normalize_email(str(payload.email))
    phone_enc: str | None = None
    phone_hash: str | None = None
    if payload.phone and payload.phone.strip():
        norm_phone = normalize_phone(payload.phone)
        phone_enc = encrypt_phone(norm_phone)
        phone_hash = hmac_digest("phone", norm_phone)

    password_hashed = hash_password(payload.password)

    conditions = [User.email == email]
    if phone_hash is not None:
        conditions.append(User.phone_hash == phone_hash)
    existing = await session.execute(select(User.id).where(or_(*conditions)).limit(1))
    if existing.scalar_one_or_none() is not None:
        raise AppError(
            code="REGISTRATION_CONFLICT",
            message="Kayıt işlemi tamamlanamadı. Bilgilerinizi kontrol edin veya giriş yapın.",
            status_code=409,
        )

    user = User(
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        email=email,
        phone_enc=phone_enc,
        phone_hash=phone_hash,
        password_hash=password_hashed,
        birth_year=payload.birth_year,
        is_adult_confirmed=True,
    )
    session.add(user)
    await session.flush()

    client_ip = get_client_ip(request)
    req_id = get_request_id(request)

    seen_types: set[str] = set()
    for item in payload.consents:
        if item.granted and item.type not in seen_types:
            seen_types.add(item.type)
            session.add(
                Consent(
                    user_id=user.id,
                    type=item.type,
                    version=item.version,
                )
            )
            record_audit_event(
                session,
                event_type="consent_granted",
                user_id=user.id,
                client_ip=client_ip,
                request_id=req_id,
                metadata={"consent_type": item.type, "version": item.version},
            )

    tokens = _issue_session_tokens(
        session,
        user_id=user.id,
        device_id=payload.device_id,
    )
    record_audit_event(
        session,
        event_type="register",
        user_id=user.id,
        client_ip=client_ip,
        request_id=req_id,
    )

    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise AppError(
            code="REGISTRATION_CONFLICT",
            message="Kayıt işlemi tamamlanamadı. Bilgilerinizi kontrol edin veya giriş yapın.",
            status_code=409,
        ) from exc

    return tokens


@router.post("/login", response_model=AuthTokenResponse)
async def login_user(
    payload: AuthLoginRequest,
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
    email_notifier: Annotated[EmailNotifier, Depends(get_email_notifier)],
) -> AuthTokenResponse:
    client_ip = get_client_ip(request)
    req_id = get_request_id(request)
    email = normalize_email(str(payload.email))
    ip_key = hmac_digest("ip", client_ip)
    acct_key = hmac_digest("email", email)

    await rate_limiter.check(f"login:ip:{ip_key}", limit=5, window_seconds=60)
    await rate_limiter.check(f"login:acct:{acct_key}", limit=5, window_seconds=60)

    result = await session.execute(
        select(User).where(User.email == email, User.deleted_at.is_(None))
    )
    user = result.scalar_one_or_none()
    now = datetime.now(UTC)

    if user is None:
        verify_password(payload.password, DUMMY_PASSWORD_HASH)
        record_audit_event(
            session,
            event_type="login_failed",
            client_ip=client_ip,
            request_id=req_id,
            metadata={"reason": "unknown_or_invalid"},
        )
        await session.commit()
        raise AppError(
            code="INVALID_CREDENTIALS",
            message=UNIFORM_LOGIN_ERROR_MESSAGE,
            status_code=401,
        )

    if user.locked_until is not None and as_utc(user.locked_until) > now:
        verify_password(payload.password, DUMMY_PASSWORD_HASH)
        record_audit_event(
            session,
            event_type="login_blocked_locked",
            user_id=user.id,
            client_ip=client_ip,
            request_id=req_id,
        )
        await session.commit()
        raise AppError(
            code="INVALID_CREDENTIALS",
            message=UNIFORM_LOGIN_ERROR_MESSAGE,
            status_code=401,
        )

    if not verify_password(payload.password, user.password_hash):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= settings.login_max_failed_attempts:
            user.locked_until = now + timedelta(minutes=settings.account_lockout_minutes)
            record_audit_event(
                session,
                event_type="account_locked",
                user_id=user.id,
                client_ip=client_ip,
                request_id=req_id,
                metadata={"lockout_minutes": settings.account_lockout_minutes},
            )
            await email_notifier.send_account_locked_alert(user.email)
        else:
            record_audit_event(
                session,
                event_type="login_failed",
                user_id=user.id,
                client_ip=client_ip,
                request_id=req_id,
                metadata={"failed_attempts": user.failed_login_attempts},
            )
        await session.commit()
        raise AppError(
            code="INVALID_CREDENTIALS",
            message=UNIFORM_LOGIN_ERROR_MESSAGE,
            status_code=401,
        )

    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = now
    tokens = _issue_session_tokens(
        session,
        user_id=user.id,
        device_id=payload.device_id,
    )
    record_audit_event(
        session,
        event_type="login_success",
        user_id=user.id,
        client_ip=client_ip,
        request_id=req_id,
    )
    await session.commit()
    return tokens


@router.post("/refresh", response_model=AuthTokenResponse)
async def refresh_access_token(
    payload: AuthRefreshRequest,
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AuthTokenResponse:
    client_ip = get_client_ip(request)
    req_id = get_request_id(request)
    claims = decode_jwt_token(payload.refresh_token, expected_type="refresh")
    jti = str(claims.get("jti", ""))

    result = await session.execute(select(RefreshToken).where(RefreshToken.jti == jti))
    token_row = result.scalar_one_or_none()
    if token_row is None:
        raise AppError(
            code="INVALID_REFRESH_TOKEN",
            message="Oturum yenileme anahtarı geçersiz.",
            status_code=401,
        )

    now = datetime.now(UTC)
    if token_row.revoked_at is not None:
        await session.execute(
            update(RefreshToken)
            .where(
                RefreshToken.family_id == token_row.family_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        record_audit_event(
            session,
            event_type="refresh_reuse_detected",
            user_id=token_row.user_id,
            client_ip=client_ip,
            request_id=req_id,
            metadata={"family_id": str(token_row.family_id)},
        )
        await session.commit()
        raise AppError(
            code="REFRESH_TOKEN_REUSED",
            message="Güvenlik ihlali tespit edildi, tüm oturum ailesi sonlandırıldı.",
            status_code=401,
        )

    if as_utc(token_row.expires_at) <= now:
        raise AppError(
            code="REFRESH_TOKEN_EXPIRED",
            message="Oturum süresi doldu, lütfen tekrar giriş yapın.",
            status_code=401,
        )

    user_res = await session.execute(
        select(User).where(User.id == token_row.user_id, User.deleted_at.is_(None))
    )
    active_user = user_res.scalar_one_or_none()
    if active_user is None:
        raise AppError(
            code="UNAUTHORIZED",
            message="Hesap aktif değil.",
            status_code=401,
        )

    active_user.last_login_at = now
    token_row.revoked_at = now
    new_tokens = _issue_session_tokens(
        session,
        user_id=token_row.user_id,
        device_id=payload.device_id or token_row.device_id,
        family_id=token_row.family_id,
    )
    record_audit_event(
        session,
        event_type="token_refreshed",
        user_id=token_row.user_id,
        client_ip=client_ip,
        request_id=req_id,
    )
    await session.commit()
    return new_tokens


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout_session(
    payload: AuthRefreshRequest,
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> Response:
    client_ip = get_client_ip(request)
    req_id = get_request_id(request)
    claims = decode_jwt_token(payload.refresh_token, expected_type="refresh")
    jti = str(claims.get("jti", ""))

    result = await session.execute(select(RefreshToken).where(RefreshToken.jti == jti))
    token_row = result.scalar_one_or_none()
    if token_row is not None:
        now = datetime.now(UTC)
        await session.execute(
            update(RefreshToken)
            .where(
                RefreshToken.family_id == token_row.family_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        record_audit_event(
            session,
            event_type="logout",
            user_id=token_row.user_id,
            client_ip=client_ip,
            request_id=req_id,
        )
        await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/logout-all", status_code=status.HTTP_204_NO_CONTENT)
async def logout_all_sessions(
    request: Request,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> Response:
    now = datetime.now(UTC)
    await session.execute(
        update(RefreshToken)
        .where(
            RefreshToken.user_id == current_user.id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )
    record_audit_event(
        session,
        event_type="logout_all",
        user_id=current_user.id,
        client_ip=get_client_ip(request),
        request_id=get_request_id(request),
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/otp/send", response_model=GenericMessageResponse)
async def send_otp(
    payload: OtpSendRequest,
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
    sms_provider: Annotated[SmsProvider, Depends(get_sms_provider)],
) -> GenericMessageResponse:
    client_ip = get_client_ip(request)
    req_id = get_request_id(request)
    normalized_target = normalize_otp_target(payload.target)
    ip_key = hmac_digest("ip", client_ip)
    target_hash = hmac_digest("otp_target", normalized_target)

    await rate_limiter.check(f"otp:ip:{ip_key}", limit=3, window_seconds=600)
    await rate_limiter.check(f"otp:target:{target_hash}", limit=3, window_seconds=600)

    if "@" in normalized_target:
        user_stmt = select(User).where(
            User.email == normalized_target, User.deleted_at.is_(None)
        )
    else:
        phone_hash = hmac_digest("phone", normalized_target)
        user_stmt = select(User).where(
            User.phone_hash == phone_hash, User.deleted_at.is_(None)
        )
    user = (await session.execute(user_stmt)).scalar_one_or_none()

    if user is not None:
        code = await _create_otp_challenge(
            session,
            target_hash=target_hash,
            purpose=payload.purpose,
        )
        await sms_provider.send_otp(normalized_target, code, payload.purpose)
        record_audit_event(
            session,
            event_type="otp_sent",
            user_id=user.id,
            client_ip=client_ip,
            request_id=req_id,
            metadata={"purpose": payload.purpose},
        )
        await session.commit()

    return GenericMessageResponse(message=UNIFORM_OTP_SEND_MESSAGE)


@router.post("/otp/verify", response_model=GenericMessageResponse)
async def verify_otp(
    payload: OtpVerifyRequest,
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> GenericMessageResponse:
    client_ip = get_client_ip(request)
    req_id = get_request_id(request)
    normalized_target = normalize_otp_target(payload.target)
    target_hash = hmac_digest("otp_target", normalized_target)

    await _verify_otp_challenge(
        session,
        target_hash=target_hash,
        purpose=payload.purpose,
        code=payload.code,
        client_ip=client_ip,
        request_id=req_id,
    )

    user: User | None = None
    if "@" in normalized_target:
        res = await session.execute(
            select(User).where(User.email == normalized_target, User.deleted_at.is_(None))
        )
        user = res.scalar_one_or_none()
    else:
        phone_hash = hmac_digest("phone", normalized_target)
        res = await session.execute(
            select(User).where(User.phone_hash == phone_hash, User.deleted_at.is_(None))
        )
        user = res.scalar_one_or_none()
        if user is not None and payload.purpose == "phone_verify":
            user.phone_verified_at = datetime.now(UTC)

    record_audit_event(
        session,
        event_type="otp_verified",
        user_id=user.id if user else None,
        client_ip=client_ip,
        request_id=req_id,
        metadata={"purpose": payload.purpose},
    )
    await session.commit()
    return GenericMessageResponse(message="Doğrulama başarılı.")


@router.post("/password/forgot", response_model=GenericMessageResponse)
async def forgot_password(
    payload: PasswordForgotRequest,
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
    email_notifier: Annotated[EmailNotifier, Depends(get_email_notifier)],
) -> GenericMessageResponse:
    client_ip = get_client_ip(request)
    req_id = get_request_id(request)
    email = normalize_email(str(payload.email))
    ip_key = hmac_digest("ip", client_ip)
    target_hash = hmac_digest("otp_target", email)

    await rate_limiter.check(f"forgot:ip:{ip_key}", limit=3, window_seconds=600)
    await rate_limiter.check(f"forgot:acct:{target_hash}", limit=3, window_seconds=600)

    user = (
        await session.execute(
            select(User).where(User.email == email, User.deleted_at.is_(None))
        )
    ).scalar_one_or_none()

    if user is not None:
        code = await _create_otp_challenge(
            session,
            target_hash=target_hash,
            purpose="password_reset",
        )
        await email_notifier.send_password_reset_code(email, code)
        record_audit_event(
            session,
            event_type="password_reset_requested",
            user_id=user.id,
            client_ip=client_ip,
            request_id=req_id,
        )
        await session.commit()

    return GenericMessageResponse(message=UNIFORM_FORGOT_MESSAGE)


@router.post("/password/reset", response_model=GenericMessageResponse)
async def reset_password(
    payload: PasswordResetRequest,
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> GenericMessageResponse:
    validate_password_strength(payload.new_password)
    client_ip = get_client_ip(request)
    req_id = get_request_id(request)
    email = normalize_email(str(payload.email))
    target_hash = hmac_digest("otp_target", email)

    await _verify_otp_challenge(
        session,
        target_hash=target_hash,
        purpose="password_reset",
        code=payload.code,
        client_ip=client_ip,
        request_id=req_id,
    )

    user = (
        await session.execute(
            select(User).where(User.email == email, User.deleted_at.is_(None))
        )
    ).scalar_one_or_none()
    if user is None:
        raise AppError(
            code="INVALID_OTP",
            message="Doğrulama kodu geçersiz veya süresi dolmuş.",
            status_code=400,
        )

    now = datetime.now(UTC)
    user.password_hash = hash_password(payload.new_password)
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = now

    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    record_audit_event(
        session,
        event_type="password_reset_completed",
        user_id=user.id,
        client_ip=client_ip,
        request_id=req_id,
    )
    await session.commit()
    return GenericMessageResponse(message="Şifreniz başarıyla güncellendi.")
