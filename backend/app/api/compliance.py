"""F13-6 & F13-7: Versioned KVKK legal texts API & Google Play Web Account/Data Deletion Portal."""

import html
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import _create_otp_challenge, _verify_otp_challenge
from app.api.deps import get_client_ip
from app.core.config import settings
from app.core.errors import AppError
from app.core.request_id import get_request_id
from app.core.security import decode_jwt_token, hmac_digest, normalize_otp_target
from app.db.session import get_db_session
from app.models.auth import User
from app.schemas.auth import GenericMessageResponse
from app.services.audit import record_audit_event
from app.services.erasure import (
    execute_biometric_and_personal_data_erasure,
    execute_full_account_erasure,
)
from app.services.fit.report_cache import FitReportCache, get_fit_report_cache
from app.services.notifications import (
    EmailNotifier,
    SmsProvider,
    get_email_notifier,
    get_sms_provider,
)
from app.services.rate_limit import RateLimiter, get_rate_limiter
from app.services.storage import (
    ObjectStorage,
    PhotoArtifactCache,
    get_object_storage,
    get_photo_cache,
)
from app.services.tryon_quota import TryOnQuotaService, get_tryon_quota_service

router = APIRouter(tags=["compliance"])

_optional_bearer = HTTPBearer(auto_error=False)

WEB_ERASURE_OTP_PURPOSE = "web_erasure"
UNIFORM_WEB_DELETION_CODE_MESSAGE = (
    "Bilgiler sistemimizle eşleşiyorsa 6 haneli silme doğrulama kodu gönderildi."
)

AccountDeletionScope = Literal["full_account", "biometric_and_tryon_data"]


@dataclass(frozen=True)
class LegalDocSpec:
    slug: str
    filename: str
    title_tr: str
    version: str
    effective_date: str
    requires_explicit_consent: bool
    fallback_summary_tr: str


LEGAL_DOCUMENTS: tuple[LegalDocSpec, ...] = (
    LegalDocSpec(
        slug="kvkk_aydinlatma",
        filename="kvkk-aydinlatma-metni-v1.0.md",
        title_tr="6698 Sayılı KVKK Kapsamında Kişisel Verilerin İşlenmesine İlişkin Aydınlatma Metni",
        version="v1.0",
        effective_date="2026-12-24",
        requires_explicit_consent=False,
        fallback_summary_tr=(
            "6698 sayılı KVKK Madde 10 uyarınca kimlik, iletişim, beden ölçüsü ve görsel "
            "verilerinizin işlenme amaçları, hukuki sebepleri, saklama süreleri ve Madde 11 "
            "kapsamındaki silme/başvuru haklarınız düzenlenmiştir."
        ),
    ),
    LegalDocSpec(
        slug="acik_riza_foto",
        filename="acik-riza-fotograf-ve-olcu-v1.0.md",
        title_tr="Tam Boy Fotoğraf, Görsel Silüet ve Vücut Ölçüleri İşleme Açık Rıza Metni",
        version="v1.0",
        effective_date="2026-12-24",
        requires_explicit_consent=True,
        fallback_summary_tr=(
            "Yüklediğiniz tam boy fotoğrafların EXIF/konum verileri temizlenerek özel şifreli "
            "depolamada yalnızca beden uyumu ve sanal giydirme (VTON) amacıyla işlenmesine "
            "ilişkin istediğiniz an geri alınabilir açık rıza beyanıdır."
        ),
    ),
    LegalDocSpec(
        slug="yurtdisi_aktarim_ai",
        filename="acik-riza-yurtdisi-ai-aktarim-v1.0.md",
        title_tr="Yurt Dışı Bulut Yapay Zekâ (Vision & VTON) Sağlayıcılarına Aktarım Açık Rızası",
        version="v1.0",
        effective_date="2026-12-24",
        requires_explicit_consent=True,
        fallback_summary_tr=(
            "6698 sayılı KVKK Madde 9 kapsamında sanal giydirme ve görsel ürün analizi için "
            "model eğitimi yapmayan (zero-data-retention / no-training) ticari yapay zekâ "
            "sağlayıcılarına geçici HTTPS aktarımına ilişkin açık rıza beyanıdır."
        ),
    ),
    LegalDocSpec(
        slug="gizlilik_politikasi",
        filename="gizlilik-politikasi-v1.0.md",
        title_tr="StyloAI Gizlilik Politikası ve Veri Güvenliği Taahhüdü",
        version="v1.0",
        effective_date="2026-12-24",
        requires_explicit_consent=False,
        fallback_summary_tr=(
            "Toplanan veriler, şifreleme standartları (Argon2id, MultiFernet, S3 SSE-AES256, "
            "TLS SSL Pinning), 30 günlük VTON TTL, 12 aylık hareketsizlik temizliği ve "
            "Google Play hesap/veri silme mekanizmalarını açıklar."
        ),
    ),
    LegalDocSpec(
        slug="kullanim_kosullari_18plus",
        filename="kullanim-kosullari-18plus-v1.0.md",
        title_tr="StyloAI Kullanım Koşulları (18+ Yaş Şartı ve Yapay Zekâ Çıktı Beyanı)",
        version="v1.0",
        effective_date="2026-12-24",
        requires_explicit_consent=False,
        fallback_summary_tr=(
            "StyloAI hizmetinden yalnızca 18 yaş ve üzeri bireylerin yararlanabileceği, "
            "sanal kabin görsellerinin tahmini yapay zekâ üretimi olduğu ve pazaryeri "
            "yönlendirme kuralları düzenlenmiştir."
        ),
    ),
)

_LEGAL_BY_SLUG: dict[str, LegalDocSpec] = {doc.slug: doc for doc in LEGAL_DOCUMENTS}


def _resolve_legal_markdown(spec: LegalDocSpec) -> str:
    repo_root_candidates = [
        Path(__file__).resolve().parents[3] / "docs" / "legal" / spec.filename,
        Path.cwd() / "docs" / "legal" / spec.filename,
        Path.cwd().parent / "docs" / "legal" / spec.filename,
    ]
    for candidate in repo_root_candidates:
        if candidate.is_file():
            return candidate.read_text(encoding="utf-8")
    return f"# {spec.title_tr}\n\nSürüm: {spec.version} ({spec.effective_date})\n\n{spec.fallback_summary_tr}\n"


class LegalDocumentSummary(BaseModel):
    slug: str
    title_tr: str
    version: str
    effective_date: str
    requires_explicit_consent: bool


class LegalDocumentDetail(LegalDocumentSummary):
    content_markdown: str


class LegalDocumentListResponse(BaseModel):
    documents: list[LegalDocumentSummary]
    support_email: str
    data_controller: str


class AccountDeletionCodeRequest(BaseModel):
    target: str = Field(..., min_length=3, max_length=255)


class AccountDeletionConfirmRequest(BaseModel):
    scope: AccountDeletionScope
    target: str | None = Field(default=None, max_length=255)
    code: str | None = Field(default=None, min_length=6, max_length=6)


class AccountDeletionReceiptResponse(BaseModel):
    status: Literal["deleted"] = "deleted"
    scope: AccountDeletionScope
    message_tr: str
    support_email: str
    completed_at: datetime
    request_id: str


@router.get("/api/v1/legal/documents", response_model=LegalDocumentListResponse, tags=["legal"])
async def list_legal_documents() -> LegalDocumentListResponse:
    return LegalDocumentListResponse(
        documents=[
            LegalDocumentSummary(
                slug=d.slug,
                title_tr=d.title_tr,
                version=d.version,
                effective_date=d.effective_date,
                requires_explicit_consent=d.requires_explicit_consent,
            )
            for d in LEGAL_DOCUMENTS
        ],
        support_email=settings.kvkk_support_email,
        data_controller=settings.kvkk_data_controller_name,
    )


@router.get(
    "/api/v1/legal/documents/{slug}",
    response_model=LegalDocumentDetail,
    tags=["legal"],
)
async def get_legal_document(slug: str) -> LegalDocumentDetail:
    spec = _LEGAL_BY_SLUG.get(slug.strip().lower())
    if spec is None:
        raise AppError(
            code="LEGAL_DOCUMENT_NOT_FOUND",
            message="İstenen hukuki metin bulunamadı.",
            status_code=404,
        )
    return LegalDocumentDetail(
        slug=spec.slug,
        title_tr=spec.title_tr,
        version=spec.version,
        effective_date=spec.effective_date,
        requires_explicit_consent=spec.requires_explicit_consent,
        content_markdown=_resolve_legal_markdown(spec),
    )


@router.get("/legal/{slug}", response_class=HTMLResponse, tags=["legal"])
async def render_legal_document_html(slug: str) -> HTMLResponse:
    detail = await get_legal_document(slug)
    escaped_title = html.escape(detail.title_tr)
    escaped_body = html.escape(detail.content_markdown)
    escaped_email = html.escape(settings.kvkk_support_email)
    page = f"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{escaped_title} — StyloAI</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; background: #FAF9F6; color: #1C1B1A; margin: 0; padding: 24px; line-height: 1.6; }}
    main {{ max-width: 820px; margin: 0 auto; background: #FFFFFF; border-radius: 16px; padding: 28px; border: 1px solid #EFECE6; }}
    h1 {{ color: #1B4332; font-size: 1.35rem; margin-top: 0; }}
    .meta {{ color: #4A4845; font-size: 0.9rem; margin-bottom: 16px; }}
    pre {{ white-space: pre-wrap; word-wrap: break-word; font-family: inherit; margin: 0; }}
    a {{ color: #1B4332; }}
  </style>
</head>
<body>
  <main>
    <h1>{escaped_title}</h1>
    <div class="meta">Sürüm: {html.escape(detail.version)} · Yürürlük: {html.escape(detail.effective_date)} · İletişim: <a href="mailto:{escaped_email}">{escaped_email}</a></div>
    <pre>{escaped_body}</pre>
  </main>
</body>
</html>"""
    return HTMLResponse(content=page, status_code=200)


@router.get("/account-deletion", response_class=HTMLResponse, tags=["compliance"])
async def render_web_account_deletion_portal() -> HTMLResponse:
    """F13-7: Google Play mandatory Web Account & Data Deletion portal."""
    support_email = html.escape(settings.kvkk_support_email)
    controller = html.escape(settings.kvkk_data_controller_name)
    portal_html = f"""<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>StyloAI — Hesap ve Kişisel Veri Silme Kapısı</title>
  <style>
    :root {{ --primary: #1B4332; --earth: #6F4E37; --bg: #FAF9F6; --card: #FFFFFF; --border: #E2DDD5; --err: #B3261E; }}
    body {{ font-family: system-ui, -apple-system, sans-serif; background: var(--bg); color: #1C1B1A; margin: 0; padding: 20px; line-height: 1.55; }}
    main {{ max-width: 680px; margin: 0 auto; background: var(--card); border: 1px solid var(--border); border-radius: 20px; padding: 28px; box-shadow: 0 4px 18px rgba(27,67,50,0.06); }}
    h1 {{ color: var(--primary); font-size: 1.45rem; margin-top: 0; }}
    h2 {{ color: var(--primary); font-size: 1.1rem; margin-top: 22px; }}
    .badge {{ display: inline-block; background: #D8F3DC; color: #081C15; padding: 4px 10px; border-radius: 999px; font-size: 0.82rem; font-weight: 600; }}
    .box {{ background: #F5F2EC; border-radius: 12px; padding: 14px; margin: 14px 0; font-size: 0.92rem; }}
    label {{ display: block; font-weight: 600; margin-top: 12px; margin-bottom: 4px; }}
    input[type="text"] {{ width: 100%; box-sizing: border-box; padding: 12px; border: 1px solid #BDB8AF; border-radius: 10px; font-size: 1rem; }}
    .radio-card {{ border: 1px solid var(--border); border-radius: 12px; padding: 12px; margin-top: 10px; display: flex; gap: 10px; align-items: flex-start; }}
    button {{ min-height: 48px; padding: 12px 18px; border-radius: 12px; border: none; font-size: 0.98rem; font-weight: 600; cursor: pointer; margin-top: 14px; width: 100%; }}
    .btn-primary {{ background: var(--primary); color: #FFFFFF; }}
    .btn-danger {{ background: var(--err); color: #FFFFFF; }}
    #statusBox {{ margin-top: 16px; padding: 12px; border-radius: 10px; display: none; font-weight: 500; }}
    footer {{ margin-top: 24px; font-size: 0.85rem; color: #4A4845; border-top: 1px solid var(--border); padding-top: 14px; }}
    a {{ color: var(--primary); }}
  </style>
</head>
<body>
  <main>
    <span class="badge">KVKK Madde 11 &amp; Google Play Veri Silme Kapısı</span>
    <h1>StyloAI Hesap ve Kişisel Veri Silme Talebi</h1>
    <p>Uygulamayı cihazınızdan kaldırmış olsanız dahi bu sayfa üzerinden kayıtlı e-posta adresiniz veya telefon numaranıza gönderilecek tek kullanımlık 6 haneli doğrulama koduyla verilerinizi kalıcı olarak silebilirsiniz.</p>

    <div class="box">
      <strong>Veri Sorumlusu:</strong> {controller}<br />
      <strong>KVKK &amp; Veri Silme Destek İletişim:</strong> <a href="mailto:{support_email}">{support_email}</a>
    </div>

    <h2>1. Adım: Doğrulama Kodu Gönder</h2>
    <label for="targetInput">Kayıtlı E-posta Adresi veya Telefon Numarası (+905...)</label>
    <input id="targetInput" type="text" autocomplete="email" placeholder="ornek@eposta.com veya +905551112233" />
    <button id="sendCodeBtn" type="button" class="btn-primary">6 Haneli Doğrulama Kodu Gönder</button>

    <h2>2. Adım: Silme Kapsamını Seçin ve Onaylayın</h2>
    <div class="radio-card">
      <input id="scopeDataOnly" type="radio" name="scope" value="biometric_and_tryon_data" checked />
      <div>
        <strong>Seçenek 1 — Yalnızca Fotoğraf, Ölçü ve Sanal Kabin (VTON) Verilerimi Sil</strong><br />
        <span>Hesabınız açık kalır; tam boy fotoğraflarınız, sanal giydirme çıktılarınız (<code>u/*</code>, <code>tryon/*</code>), vücut ölçüleriniz, uyum raporlarınız ve gardırop kayıtlarınız kalıcı olarak silinir.</span>
      </div>
    </div>
    <div class="radio-card">
      <input id="scopeFullAccount" type="radio" name="scope" value="full_account" />
      <div>
        <strong>Seçenek 2 — Tüm Hesabımı ve Tüm Verilerimi Kalıcı Olarak Sil</strong><br />
        <span>Hesabınız, tüm aktif oturumlarınız, rıza kayıtlarınız, fotoğraflarınız, ölçüleriniz ve sanal kabin çıktılarınız geri döndürülemez biçimde silinir. (Yalnızca PII içermeyen tek yönlü HMAC denetim izleri yasal yükümlülük gereği tutulur.)</span>
      </div>
    </div>

    <label for="codeInput">6 Haneli Doğrulama Kodu</label>
    <input id="codeInput" type="text" inputmode="numeric" maxlength="6" placeholder="000000" />
    <button id="confirmDeleteBtn" type="button" class="btn-danger">Seçili Silme İşlemini Kalıcı Olarak Uygula</button>

    <div id="statusBox" role="status" aria-live="polite"></div>

    <footer>
      Hukuki Belgeler:
      <a href="/legal/kvkk_aydinlatma">KVKK Aydınlatma Metni</a> ·
      <a href="/legal/gizlilik_politikasi">Gizlilik Politikası</a> ·
      <a href="/legal/kullanim_kosullari_18plus">Kullanım Koşulları (18+)</a>
    </footer>
  </main>
  <script>
    const statusBox = document.getElementById('statusBox');
    function showStatus(msg, isError) {{
      statusBox.style.display = 'block';
      statusBox.style.background = isError ? '#F9DEDC' : '#D8F3DC';
      statusBox.style.color = isError ? '#410E0B' : '#081C15';
      statusBox.textContent = msg;
    }}
    document.getElementById('sendCodeBtn').addEventListener('click', async () => {{
      const target = document.getElementById('targetInput').value.trim();
      if (!target) {{ showStatus('Lütfen e-posta veya telefon numaranızı girin.', true); return; }}
      const res = await fetch('/api/v1/account-deletion/request-code', {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify({{ target }})
      }});
      const body = await res.json();
      if (res.ok) showStatus(body.message, false);
      else showStatus((body.error && body.error.message) || 'İstek başarısız.', true);
    }});
    document.getElementById('confirmDeleteBtn').addEventListener('click', async () => {{
      const target = document.getElementById('targetInput').value.trim();
      const code = document.getElementById('codeInput').value.trim();
      const scope = document.querySelector('input[name="scope"]:checked').value;
      const res = await fetch('/api/v1/account-deletion/confirm', {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify({{ scope, target, code }})
      }});
      const body = await res.json();
      if (res.ok) showStatus(body.message_tr + ' (Referans: ' + body.request_id + ')', false);
      else showStatus((body.error && body.error.message) || 'Doğrulama başarısız.', true);
    }});
  </script>
</body>
</html>"""
    return HTMLResponse(content=portal_html, status_code=200)


@router.post(
    "/api/v1/account-deletion/request-code",
    response_model=GenericMessageResponse,
    tags=["compliance"],
)
async def request_web_deletion_code(
    payload: AccountDeletionCodeRequest,
    request: Request,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
    sms_provider: Annotated[SmsProvider, Depends(get_sms_provider)],
    email_notifier: Annotated[EmailNotifier, Depends(get_email_notifier)],
) -> GenericMessageResponse:
    client_ip = get_client_ip(request)
    req_id = get_request_id(request)
    normalized_target = normalize_otp_target(payload.target)
    ip_key = hmac_digest("ip", client_ip)
    target_hash = hmac_digest("otp_target", normalized_target)

    await rate_limiter.check(f"web_delete:ip:{ip_key}", limit=3, window_seconds=600)
    await rate_limiter.check(f"web_delete:target:{target_hash}", limit=3, window_seconds=600)

    if "@" in normalized_target:
        user_stmt = select(User).where(
            User.email == normalized_target,
            User.deleted_at.is_(None),
        )
    else:
        phone_hash = hmac_digest("phone", normalized_target)
        user_stmt = select(User).where(
            User.phone_hash == phone_hash,
            User.deleted_at.is_(None),
        )
    user = (await session.execute(user_stmt)).scalar_one_or_none()

    if user is not None:
        code = await _create_otp_challenge(
            session,
            target_hash=target_hash,
            purpose=WEB_ERASURE_OTP_PURPOSE,
        )
        if "@" in normalized_target:
            await email_notifier.send_account_deletion_code(normalized_target, code)
        else:
            await sms_provider.send_otp(normalized_target, code, WEB_ERASURE_OTP_PURPOSE)

        record_audit_event(
            session,
            event_type="web_erasure_code_sent",
            user_id=user.id,
            client_ip=client_ip,
            request_id=req_id,
        )
        await session.commit()

    return GenericMessageResponse(message=UNIFORM_WEB_DELETION_CODE_MESSAGE)


async def _resolve_user_for_web_erasure(
    payload: AccountDeletionConfirmRequest,
    credentials: HTTPAuthorizationCredentials | None,
    session: AsyncSession,
    *,
    client_ip: str,
    request_id: str,
) -> User:
    if credentials is not None and credentials.scheme.lower() == "bearer":
        claims = decode_jwt_token(credentials.credentials, expected_type="access")
        try:
            uid = uuid.UUID(str(claims["sub"]))
        except (KeyError, ValueError) as exc:
            raise AppError(
                code="UNAUTHORIZED",
                message="Oturum doğrulaması başarısız.",
                status_code=401,
            ) from exc
        user = (
            await session.execute(
                select(User).where(User.id == uid, User.deleted_at.is_(None))
            )
        ).scalar_one_or_none()
        if user is None:
            raise AppError(
                code="UNAUTHORIZED",
                message="Aktif kullanıcı hesabı bulunamadı.",
                status_code=401,
            )
        return user

    if not payload.target or not payload.code:
        raise AppError(
            code="VERIFICATION_REQUIRED",
            message=(
                "Silme işlemi için geçerli oturum anahtarı veya 6 haneli doğrulama kodu "
                "girilmelidir."
            ),
            status_code=422,
        )

    normalized_target = normalize_otp_target(payload.target)
    target_hash = hmac_digest("otp_target", normalized_target)
    await _verify_otp_challenge(
        session,
        target_hash=target_hash,
        purpose=WEB_ERASURE_OTP_PURPOSE,
        code=payload.code,
        client_ip=client_ip,
        request_id=request_id,
    )

    if "@" in normalized_target:
        user_stmt = select(User).where(
            User.email == normalized_target,
            User.deleted_at.is_(None),
        )
    else:
        phone_hash = hmac_digest("phone", normalized_target)
        user_stmt = select(User).where(
            User.phone_hash == phone_hash,
            User.deleted_at.is_(None),
        )
    user = (await session.execute(user_stmt)).scalar_one_or_none()
    if user is None:
        raise AppError(
            code="INVALID_OTP",
            message="Doğrulama kodu geçersiz veya süresi dolmuş.",
            status_code=400,
        )
    return user


@router.post(
    "/api/v1/account-deletion/confirm",
    response_model=AccountDeletionReceiptResponse,
    tags=["compliance"],
)
async def confirm_web_account_or_data_deletion(
    payload: AccountDeletionConfirmRequest,
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_optional_bearer)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
    storage: Annotated[ObjectStorage, Depends(get_object_storage)],
    photo_cache: Annotated[PhotoArtifactCache, Depends(get_photo_cache)],
    fit_cache: Annotated[FitReportCache, Depends(get_fit_report_cache)],
    quota_service: Annotated[TryOnQuotaService, Depends(get_tryon_quota_service)],
) -> AccountDeletionReceiptResponse:
    client_ip = get_client_ip(request)
    req_id = get_request_id(request)
    user = await _resolve_user_for_web_erasure(
        payload,
        credentials,
        session,
        client_ip=client_ip,
        request_id=req_id,
    )
    user_id = user.id
    now = datetime.now(UTC)

    if payload.scope == "full_account":
        await execute_full_account_erasure(
            session,
            user=user,
            storage=storage,
            photo_cache=photo_cache,
            fit_cache=fit_cache,
            quota_service=quota_service,
        )
        record_audit_event(
            session,
            event_type="web_account_deleted",
            user_id=user_id,
            client_ip=client_ip,
            request_id=req_id,
            metadata={"channel": "web_portal"},
        )
        message_tr = (
            "Hesabınız, tüm oturumlarınız, fotoğraflarınız, ölçüleriniz ve sanal kabin "
            "verileriniz kalıcı olarak silindi."
        )
    else:
        await execute_biometric_and_personal_data_erasure(
            session,
            user=user,
            storage=storage,
            photo_cache=photo_cache,
            fit_cache=fit_cache,
            quota_service=quota_service,
        )
        record_audit_event(
            session,
            event_type="web_biometric_data_deleted",
            user_id=user_id,
            client_ip=client_ip,
            request_id=req_id,
            metadata={"channel": "web_portal"},
        )
        message_tr = (
            "Tam boy fotoğrafınız, vücut ölçüleriniz, sanal kabin çıktılarınız ve gardırop "
            "verileriniz kalıcı olarak silindi. Hesabınız açık kalmaya devam ediyor."
        )

    await session.commit()
    return AccountDeletionReceiptResponse(
        status="deleted",
        scope=payload.scope,
        message_tr=message_tr,
        support_email=settings.kvkk_support_email,
        completed_at=now,
        request_id=req_id,
    )
