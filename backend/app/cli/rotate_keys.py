"""F13-4: CLI & service utility for MultiFernet `users.phone_enc` key rotation."""

import argparse
import asyncio
from dataclasses import dataclass

from cryptography.fernet import MultiFernet
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_phone_multi_fernet, rotate_phone_ciphertext
from app.db.session import AsyncSessionLocal
from app.models.auth import User
from app.services.audit import record_audit_event


@dataclass(frozen=True)
class PhoneKeyRotationResult:
    scanned_users: int
    rotated_users: int
    dry_run: bool


async def rotate_encrypted_phones(
    session: AsyncSession,
    *,
    multi_fernet: MultiFernet | None = None,
    batch_size: int = 200,
    dry_run: bool = False,
) -> PhoneKeyRotationResult:
    """Decrypt every non-null `users.phone_enc` with active/legacy keys and re-encrypt."""
    mf = multi_fernet or get_phone_multi_fernet()
    stmt = (
        select(User)
        .where(User.phone_enc.is_not(None))
        .order_by(User.created_at.asc(), User.id.asc())
    )
    users = list((await session.execute(stmt)).scalars().all())
    scanned = len(users)
    rotated = 0

    for idx, user in enumerate(users, start=1):
        if not user.phone_enc:
            continue
        new_token = rotate_phone_ciphertext(user.phone_enc, multi_fernet=mf)
        rotated += 1
        if not dry_run:
            user.phone_enc = new_token
            if idx % max(1, batch_size) == 0:
                await session.flush()

    if not dry_run and rotated > 0:
        record_audit_event(
            session,
            event_type="phone_encryption_keys_rotated",
            metadata={"scanned_users": scanned, "rotated_users": rotated},
        )
        await session.commit()
    elif dry_run:
        await session.rollback()

    return PhoneKeyRotationResult(
        scanned_users=scanned,
        rotated_users=rotated,
        dry_run=dry_run,
    )


async def _run_cli(batch_size: int, dry_run: bool) -> int:
    async with AsyncSessionLocal() as session:
        result = await rotate_encrypted_phones(
            session,
            batch_size=batch_size,
            dry_run=dry_run,
        )
    mode = "DRY-RUN" if result.dry_run else "COMMITTED"
    print(
        f"[{mode}] Phone encryption key rotation finished: "
        f"scanned={result.scanned_users} rotated={result.rotated_users}"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Rotate encrypted user phone numbers (users.phone_enc) using MultiFernet."
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=200,
        help="Database flush batch size (default: 200).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Verify decryption with MultiFernet without modifying database rows.",
    )
    args = parser.parse_args()
    return asyncio.run(_run_cli(batch_size=args.batch_size, dry_run=args.dry_run))


if __name__ == "__main__":
    raise SystemExit(main())
