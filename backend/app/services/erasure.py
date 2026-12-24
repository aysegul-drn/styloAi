"""F13-5 & F13-7: Unified KVKK / Google Play right-to-erasure execution across DB, Redis, and S3."""

from contextlib import suppress
from datetime import UTC, datetime

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decrypt_phone, hmac_digest
from app.models.auth import Consent, OtpChallenge, RefreshToken, User
from app.models.body import BodyProfile
from app.models.fit import FitFeedback, FitReport
from app.models.product import Product
from app.models.tryon import CostLedgerEntry, TryOnDeadLetter, TryOnJob, TryOnReport
from app.models.wardrobe import SavedOutfit, WardrobeItem
from app.services.fit.report_cache import FitReportCache
from app.services.storage import (
    ObjectStorage,
    PhotoArtifactCache,
    purge_user_photo_and_derivatives,
)
from app.services.tryon_quota import TryOnQuotaService


async def _purge_user_tryon_dependents(session: AsyncSession, user: User) -> None:
    job_ids = list(
        (
            await session.execute(select(TryOnJob.id).where(TryOnJob.user_id == user.id))
        ).scalars().all()
    )
    if job_ids:
        await session.execute(delete(TryOnReport).where(TryOnReport.job_id.in_(job_ids)))
    await session.execute(delete(TryOnDeadLetter).where(TryOnDeadLetter.user_id == user.id))
    await session.execute(delete(CostLedgerEntry).where(CostLedgerEntry.user_id == user.id))


async def _purge_private_user_products(session: AsyncSession, user: User) -> None:
    # Delete private screenshot-only products uploaded by this user; detach shared marketplace URLs
    await session.execute(
        delete(Product).where(
            Product.created_by_user_id == user.id,
            Product.normalized_url.is_(None),
        )
    )
    await session.execute(
        update(Product)
        .where(Product.created_by_user_id == user.id)
        .values(created_by_user_id=None)
    )


async def execute_biometric_and_personal_data_erasure(
    session: AsyncSession,
    *,
    user: User,
    storage: ObjectStorage,
    photo_cache: PhotoArtifactCache,
    fit_cache: FitReportCache,
    quota_service: TryOnQuotaService | None = None,
) -> None:
    """Erase full-body photos, VTON outputs, measurements, fit reports, wardrobe, and PII."""
    now = datetime.now(UTC)
    user.phone_enc = None
    user.phone_hash = None
    user.phone_verified_at = None
    user.birth_year = None
    user.data_cleared_at = now

    await session.execute(delete(SavedOutfit).where(SavedOutfit.user_id == user.id))
    await session.execute(delete(WardrobeItem).where(WardrobeItem.user_id == user.id))
    await session.execute(delete(FitFeedback).where(FitFeedback.user_id == user.id))
    await session.execute(delete(FitReport).where(FitReport.user_id == user.id))
    await session.execute(delete(BodyProfile).where(BodyProfile.user_id == user.id))
    await _purge_user_tryon_dependents(session, user)

    await purge_user_photo_and_derivatives(
        session,
        user_id=user.id,
        storage=storage,
        cache=photo_cache,
    )
    await fit_cache.invalidate_user(user.id)
    if quota_service is not None:
        await quota_service.purge_user(user.id)
    await _purge_private_user_products(session, user)

    await session.execute(
        update(Consent)
        .where(
            Consent.user_id == user.id,
            Consent.type != "kvkk_aydinlatma",
            Consent.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )


async def execute_full_account_erasure(
    session: AsyncSession,
    *,
    user: User,
    storage: ObjectStorage,
    photo_cache: PhotoArtifactCache,
    fit_cache: FitReportCache,
    quota_service: TryOnQuotaService | None = None,
) -> None:
    """Permanently delete account, sessions, consents, DB rows, Redis caches, and S3 prefixes."""
    user_id = user.id
    target_hashes = [hmac_digest("otp_target", user.email)]
    if user.phone_enc:
        with suppress(Exception):
            decrypted_phone = decrypt_phone(user.phone_enc)
            target_hashes.append(hmac_digest("otp_target", decrypted_phone))

    await session.execute(delete(SavedOutfit).where(SavedOutfit.user_id == user_id))
    await session.execute(delete(WardrobeItem).where(WardrobeItem.user_id == user_id))
    await session.execute(delete(FitFeedback).where(FitFeedback.user_id == user_id))
    await session.execute(delete(FitReport).where(FitReport.user_id == user_id))
    await session.execute(delete(BodyProfile).where(BodyProfile.user_id == user_id))
    await _purge_user_tryon_dependents(session, user)

    await purge_user_photo_and_derivatives(
        session,
        user_id=user_id,
        storage=storage,
        cache=photo_cache,
    )
    await fit_cache.invalidate_user(user_id)
    if quota_service is not None:
        await quota_service.purge_user(user_id)
    await _purge_private_user_products(session, user)

    await session.execute(
        delete(OtpChallenge).where(OtpChallenge.target_hash.in_(target_hashes))
    )
    await session.execute(delete(RefreshToken).where(RefreshToken.user_id == user_id))
    await session.execute(delete(Consent).where(Consent.user_id == user_id))
    await session.delete(user)
