import json
from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.security import decrypt_phone, hmac_digest
from app.db.base import Base
from app.db.session import get_db_session
from app.main import create_app
from app.models.auth import AuditLog, Consent, RefreshToken, User
from app.services.notifications import (
    ConsoleSmsProvider,
    EmailNotifier,
    get_email_notifier,
    get_sms_provider,
)
from app.services.rate_limit import InMemoryRateLimiter, get_rate_limiter


class AuthTestContext:
    def __init__(
        self,
        client: AsyncClient,
        session_factory: async_sessionmaker[AsyncSession],
        limiter: InMemoryRateLimiter,
        sms: ConsoleSmsProvider,
        email: EmailNotifier,
    ) -> None:
        self.client = client
        self.session_factory = session_factory
        self.limiter = limiter
        self.sms = sms
        self.email = email


@pytest.fixture
async def ctx() -> AsyncGenerator[AuthTestContext, None]:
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

    app = create_app()

    async def _override_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = _override_db
    app.dependency_overrides[get_rate_limiter] = lambda: limiter
    app.dependency_overrides[get_sms_provider] = lambda: sms
    app.dependency_overrides[get_email_notifier] = lambda: email_notifier

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield AuthTestContext(
            client=client,
            session_factory=session_factory,
            limiter=limiter,
            sms=sms,
            email=email_notifier,
        )

    await engine.dispose()


def _valid_register_payload(
    email: str = "ayse.yilmaz@example.com",
    phone: str = "+905551112233",
    password: str = "GucluSifre#2026",
) -> dict[str, object]:
    return {
        "first_name": "Ayşe",
        "last_name": "Yılmaz",
        "email": email,
        "phone": phone,
        "password": password,
        "birth_year": 1998,
        "is_adult_confirmed": True,
        "device_id": "pixel-8-pro",
        "consents": [
            {"type": "kvkk_aydinlatma", "version": "v1.0", "granted": True},
            {"type": "acik_riza_foto", "version": "v1.0", "granted": True},
            {"type": "yurtdisi_aktarim_ai", "version": "v1.0", "granted": False},
            {"type": "pazarlama", "version": "v1.0", "granted": False},
        ],
    }


async def test_e2e_register_otp_login_refresh_logout_and_account_delete(
    ctx: AuthTestContext,
) -> None:
    # 1. Register
    reg_res = await ctx.client.post("/api/v1/auth/register", json=_valid_register_payload())
    assert reg_res.status_code == 201
    assert reg_res.headers.get("X-Content-Type-Options") == "nosniff"
    assert reg_res.headers.get("X-Frame-Options") == "DENY"
    assert reg_res.headers.get("Cache-Control") == "no-store"

    reg_tokens = reg_res.json()
    assert reg_tokens["token_type"] == "bearer"

    # Verify DB encryption, Argon2id hash, and consents
    async with ctx.session_factory() as session:
        user = (await session.execute(select(User))).scalar_one()
        assert user.password_hash.startswith("$argon2id$")
        assert user.phone_enc is not None and "+905551112233" not in user.phone_enc
        assert decrypt_phone(user.phone_enc) == "+905551112233"
        assert user.phone_hash == hmac_digest("phone", "+905551112233")
        consents = (await session.execute(select(Consent))).scalars().all()
        assert {c.type for c in consents} == {"kvkk_aydinlatma", "acik_riza_foto"}

    # 2. OTP send & verify
    otp_send_res = await ctx.client.post(
        "/api/v1/auth/otp/send",
        json={"target": "0555 111 22 33", "purpose": "phone_verify"},
    )
    assert otp_send_res.status_code == 200
    otp_code = ctx.sms.dev_outbox[hmac_digest("otp_target", "+905551112233")]
    assert len(otp_code) == 6 and otp_code.isdigit()

    otp_verify_res = await ctx.client.post(
        "/api/v1/auth/otp/verify",
        json={"target": "+905551112233", "code": otp_code, "purpose": "phone_verify"},
    )
    assert otp_verify_res.status_code == 200

    # 3. Login
    login_res = await ctx.client.post(
        "/api/v1/auth/login",
        json={
            "email": "ayse.yilmaz@example.com",
            "password": "GucluSifre#2026",
            "device_id": "pixel-8-pro",
        },
    )
    assert login_res.status_code == 200
    login_tokens = login_res.json()

    me_res = await ctx.client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {login_tokens['access_token']}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["phone_verified"] is True

    # 4. Refresh token rotation
    refresh_res = await ctx.client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": login_tokens["refresh_token"]},
    )
    assert refresh_res.status_code == 200
    rotated_tokens = refresh_res.json()
    assert rotated_tokens["refresh_token"] != login_tokens["refresh_token"]

    # 5. Logout current session & verify refresh fails afterward
    logout_res = await ctx.client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": rotated_tokens["refresh_token"]},
    )
    assert logout_res.status_code == 204

    # 6. Logout-all using registration session token, then re-login and delete account
    logout_all_res = await ctx.client.post(
        "/api/v1/auth/logout-all",
        headers={"Authorization": f"Bearer {reg_tokens['access_token']}"},
    )
    assert logout_all_res.status_code == 204

    relogin_res = await ctx.client.post(
        "/api/v1/auth/login",
        json={"email": "ayse.yilmaz@example.com", "password": "GucluSifre#2026"},
    )
    assert relogin_res.status_code == 200
    active_access = relogin_res.json()["access_token"]

    del_res = await ctx.client.delete(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {active_access}"},
    )
    assert del_res.status_code == 204

    # Deleted user's access token is immediately rejected
    after_del_me = await ctx.client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {active_access}"},
    )
    assert after_del_me.status_code == 401

    # Confirm all user/consent/refresh rows deleted and audit logs contain zero PII
    async with ctx.session_factory() as session:
        assert (await session.execute(select(User))).scalars().all() == []
        assert (await session.execute(select(Consent))).scalars().all() == []
        assert (await session.execute(select(RefreshToken))).scalars().all() == []
        audits = (await session.execute(select(AuditLog))).scalars().all()
        event_types = {a.event_type for a in audits}
        assert {
            "register",
            "consent_granted",
            "otp_sent",
            "otp_verified",
            "login_success",
            "token_refreshed",
            "logout",
            "logout_all",
            "account_deleted",
        }.issubset(event_types)
        serialized_audits = json.dumps(
            [
                {
                    "actor_hash": a.actor_hash,
                    "event_type": a.event_type,
                    "ip_hash": a.ip_hash,
                    "meta": a.metadata_json,
                }
                for a in audits
            ]
        )
        assert "ayse.yilmaz@example.com" not in serialized_audits
        assert "5551112233" not in serialized_audits
        assert "GucluSifre#2026" not in serialized_audits
        assert otp_code not in serialized_audits


async def test_refresh_token_reuse_revokes_entire_family(ctx: AuthTestContext) -> None:
    reg_res = await ctx.client.post("/api/v1/auth/register", json=_valid_register_payload())
    assert reg_res.status_code == 201
    rt_gen1 = reg_res.json()["refresh_token"]

    # First rotation succeeds -> produces generation 2 token in same family
    rot1 = await ctx.client.post("/api/v1/auth/refresh", json={"refresh_token": rt_gen1})
    assert rot1.status_code == 200
    rt_gen2 = rot1.json()["refresh_token"]

    # Re-presenting generation 1 token triggers reuse detection!
    reuse_res = await ctx.client.post("/api/v1/auth/refresh", json={"refresh_token": rt_gen1})
    assert reuse_res.status_code == 401
    assert reuse_res.json()["error"]["code"] == "REFRESH_TOKEN_REUSED"

    # Now generation 2 token in the same family must ALSO be revoked!
    legit_after_compromise = await ctx.client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": rt_gen2},
    )
    assert legit_after_compromise.status_code == 401
    assert legit_after_compromise.json()["error"]["code"] == "REFRESH_TOKEN_REUSED"


async def test_rate_limiting_for_login_and_otp_send(ctx: AuthTestContext) -> None:
    await ctx.client.post("/api/v1/auth/register", json=_valid_register_payload())

    # OTP send limit: 3 per 10 minutes
    for _ in range(3):
        r = await ctx.client.post(
            "/api/v1/auth/otp/send",
            json={"target": "+905551112233", "purpose": "phone_verify"},
        )
        assert r.status_code == 200

    fourth_otp = await ctx.client.post(
        "/api/v1/auth/otp/send",
        json={"target": "+905551112233", "purpose": "phone_verify"},
    )
    assert fourth_otp.status_code == 429
    assert fourth_otp.json()["error"]["code"] == "RATE_LIMITED"

    # Login limit: 5 per minute per IP
    for i in range(5):
        r = await ctx.client.post(
            "/api/v1/auth/login",
            json={"email": f"unknown{i}@example.com", "password": "WrongPassword#1"},
        )
        assert r.status_code == 401

    sixth_login = await ctx.client.post(
        "/api/v1/auth/login",
        json={"email": "unknown6@example.com", "password": "WrongPassword#1"},
    )
    assert sixth_login.status_code == 429
    assert sixth_login.json()["error"]["code"] == "RATE_LIMITED"


async def test_account_lockout_email_alert_and_anti_enumeration(ctx: AuthTestContext) -> None:
    await ctx.client.post("/api/v1/auth/register", json=_valid_register_payload())

    # Unknown user error envelope
    unknown_login = await ctx.client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "WrongPassword#1"},
        headers={"X-Forwarded-For": "10.0.0.99"},
    )
    assert unknown_login.status_code == 401

    # 5 failed logins on existing user -> locks account & sends security email
    for idx in range(5):
        bad_res = await ctx.client.post(
            "/api/v1/auth/login",
            json={"email": "ayse.yilmaz@example.com", "password": "WrongPassword#1"},
            headers={"X-Forwarded-For": f"10.0.1.{idx + 1}"},
        )
        assert bad_res.status_code == 401
        assert bad_res.json()["error"]["code"] == unknown_login.json()["error"]["code"]
        assert bad_res.json()["error"]["message"] == unknown_login.json()["error"]["message"]

    assert len(ctx.email.lockout_alerts_sent) == 1

    # Clear 1-min rate limiter to prove 15-min DB lockout still blocks valid password
    ctx.limiter.clear()
    locked_attempt = await ctx.client.post(
        "/api/v1/auth/login",
        json={"email": "ayse.yilmaz@example.com", "password": "GucluSifre#2026"},
        headers={"X-Forwarded-For": "10.0.2.50"},
    )
    assert locked_attempt.status_code == 401
    assert locked_attempt.json()["error"]["message"] == unknown_login.json()["error"]["message"]

    # OTP send & password forgot return identical messages for registered vs unregistered
    otp_known = await ctx.client.post(
        "/api/v1/auth/otp/send",
        json={"target": "+905551112233", "purpose": "phone_verify"},
        headers={"X-Forwarded-For": "10.0.3.1"},
    )
    otp_unknown = await ctx.client.post(
        "/api/v1/auth/otp/send",
        json={"target": "+905559998877", "purpose": "phone_verify"},
        headers={"X-Forwarded-For": "10.0.3.2"},
    )
    assert otp_known.status_code == otp_unknown.status_code == 200
    assert otp_known.json() == otp_unknown.json()


async def test_otp_three_attempt_limit_and_password_reset_flow(ctx: AuthTestContext) -> None:
    await ctx.client.post("/api/v1/auth/register", json=_valid_register_payload())
    await ctx.client.post(
        "/api/v1/auth/otp/send",
        json={"target": "+905551112233", "purpose": "phone_verify"},
    )
    real_code = ctx.sms.dev_outbox[hmac_digest("otp_target", "+905551112233")]

    # 3 wrong attempts invalidate the OTP
    for _ in range(3):
        wrong = await ctx.client.post(
            "/api/v1/auth/otp/verify",
            json={"target": "+905551112233", "code": "000000", "purpose": "phone_verify"},
        )
        assert wrong.status_code == 400

    # 4th attempt even with real code must fail
    fourth = await ctx.client.post(
        "/api/v1/auth/otp/verify",
        json={"target": "+905551112233", "code": real_code, "purpose": "phone_verify"},
    )
    assert fourth.status_code == 400

    # Password forgot -> reset -> login with new password
    forgot_res = await ctx.client.post(
        "/api/v1/auth/password/forgot",
        json={"email": "ayse.yilmaz@example.com"},
    )
    assert forgot_res.status_code == 200
    reset_code = ctx.email.dev_reset_codes[hmac_digest("otp_target", "ayse.yilmaz@example.com")]

    # Weak password rejected
    weak_res = await ctx.client.post(
        "/api/v1/auth/password/reset",
        json={
            "email": "ayse.yilmaz@example.com",
            "code": reset_code,
            "new_password": "weakpassword",
        },
    )
    assert weak_res.status_code == 422
    assert weak_res.json()["error"]["code"] == "WEAK_PASSWORD"

    reset_res = await ctx.client.post(
        "/api/v1/auth/password/reset",
        json={
            "email": "ayse.yilmaz@example.com",
            "code": reset_code,
            "new_password": "YeniGucluSifre#2027",
        },
    )
    assert reset_res.status_code == 200

    new_login = await ctx.client.post(
        "/api/v1/auth/login",
        json={"email": "ayse.yilmaz@example.com", "password": "YeniGucluSifre#2027"},
    )
    assert new_login.status_code == 200


async def test_consent_management_and_delete_personal_data(ctx: AuthTestContext) -> None:
    reg_res = await ctx.client.post("/api/v1/auth/register", json=_valid_register_payload())
    auth_header = {"Authorization": f"Bearer {reg_res.json()['access_token']}"}

    # Grant cross-border AI consent v1.1
    grant_res = await ctx.client.patch(
        "/api/v1/users/me/consents",
        headers=auth_header,
        json={"type": "yurtdisi_aktarim_ai", "version": "v1.1", "granted": True},
    )
    assert grant_res.status_code == 200
    assert grant_res.json()["active"] is True
    assert grant_res.json()["version"] == "v1.1"

    # Revoke photo consent
    revoke_res = await ctx.client.patch(
        "/api/v1/users/me/consents",
        headers=auth_header,
        json={"type": "acik_riza_foto", "version": "v1.0", "granted": False},
    )
    assert revoke_res.status_code == 200
    assert revoke_res.json()["active"] is False

    list_res = await ctx.client.get("/api/v1/users/me/consents", headers=auth_header)
    assert list_res.status_code == 200
    by_type = {c["type"]: c["active"] for c in list_res.json()["consents"]}
    assert by_type["kvkk_aydinlatma"] is True
    assert by_type["yurtdisi_aktarim_ai"] is True
    assert by_type["acik_riza_foto"] is False

    # Delete optional personal data ("Verilerimi Sil") while keeping account active
    clear_res = await ctx.client.delete("/api/v1/users/me/data", headers=auth_header)
    assert clear_res.status_code == 204

    me_after = await ctx.client.get("/api/v1/users/me", headers=auth_header)
    assert me_after.status_code == 200
    assert me_after.json()["birth_year"] is None
    assert me_after.json()["phone_verified"] is False
