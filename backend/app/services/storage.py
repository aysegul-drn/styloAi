"""Private object storage with SSE, 15-minute presigned URLs, ownership enforcement, and cache.

Security invariants:
- Never generate public URLs or set public ACLs.
- Object keys follow `u/{user_uuid}/{random}.webp` and `tryon/{user_uuid}/{job_uuid}.webp`.
- Cross-user access raises 403 `FORBIDDEN_OBJECT_ACCESS`.
"""

import asyncio
import base64
import hashlib
import secrets
import time
import uuid
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import quote

from cryptography.fernet import Fernet
from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.errors import AppError
from app.core.security import hmac_digest
from app.models.body import BodyPhoto
from app.models.tryon import TryOnJob


def generate_body_photo_object_key(user_id: uuid.UUID) -> str:
    return f"u/{user_id}/{secrets.token_hex(16)}.webp"


def generate_vton_result_object_key(user_id: uuid.UUID, job_id: uuid.UUID) -> str:
    return f"tryon/{user_id}/{job_id}.webp"


def user_object_prefix(user_id: uuid.UUID) -> str:
    return f"u/{user_id}/"


def user_tryon_object_prefix(user_id: uuid.UUID) -> str:
    return f"tryon/{user_id}/"


def assert_user_owns_object_key(user_id: uuid.UUID, object_key: str) -> None:
    cleaned = object_key.strip()
    allowed_prefixes = (user_object_prefix(user_id), user_tryon_object_prefix(user_id))
    matched_prefix = next((p for p in allowed_prefixes if cleaned.startswith(p)), None)
    if (
        not cleaned
        or cleaned.startswith("/")
        or "\\" in cleaned
        or ".." in cleaned.split("/")
        or matched_prefix is None
        or len(cleaned) <= len(matched_prefix)
    ):
        raise AppError(
            code="FORBIDDEN_OBJECT_ACCESS",
            message="Bu nesneye erişim yetkiniz bulunmuyor.",
            status_code=403,
        )


@dataclass(frozen=True)
class StoredEncryptedBlob:
    ciphertext: bytes
    content_type: str
    sse_algorithm: str


class ObjectStorage(Protocol):
    async def put_private_object(
        self,
        *,
        object_key: str,
        data: bytes,
        content_type: str = "image/webp",
    ) -> None: ...

    async def object_exists(self, object_key: str) -> bool: ...

    async def get_private_object_bytes(
        self,
        *,
        requesting_user_id: uuid.UUID,
        object_key: str,
    ) -> bytes: ...

    async def create_presigned_download_url(
        self,
        *,
        requesting_user_id: uuid.UUID,
        object_key: str,
        expires_in_seconds: int | None = None,
    ) -> tuple[str, int]: ...

    async def delete_object(self, object_key: str) -> None: ...

    async def delete_prefix(self, prefix: str) -> int: ...

    async def check_health(self) -> bool: ...


def _storage_sse_fernet() -> Fernet:
    key_material = hashlib.sha256(
        f"storage-sse:{settings.pii_hmac_secret}".encode()
    ).digest()
    return Fernet(base64.urlsafe_b64encode(key_material))


class EncryptedMemoryObjectStorage:
    """Private in-memory bucket with Fernet SSE at rest and 15-min HMAC presigned URLs."""

    def __init__(self, bucket_name: str | None = None) -> None:
        self.bucket_name = bucket_name or settings.s3_bucket_name
        self._fernet = _storage_sse_fernet()
        self._objects: dict[str, StoredEncryptedBlob] = {}

    async def put_private_object(
        self,
        *,
        object_key: str,
        data: bytes,
        content_type: str = "image/webp",
    ) -> None:
        ciphertext = self._fernet.encrypt(data)
        self._objects[object_key] = StoredEncryptedBlob(
            ciphertext=ciphertext,
            content_type=content_type,
            sse_algorithm="AES256-FERNET",
        )

    async def object_exists(self, object_key: str) -> bool:
        return object_key in self._objects

    async def get_private_object_bytes(
        self,
        *,
        requesting_user_id: uuid.UUID,
        object_key: str,
    ) -> bytes:
        assert_user_owns_object_key(requesting_user_id, object_key)
        blob = self._objects.get(object_key)
        if blob is None:
            raise AppError(
                code="OBJECT_NOT_FOUND",
                message="İstenen görsel nesnesi bulunamadı.",
                status_code=404,
            )
        return self._fernet.decrypt(blob.ciphertext)

    async def create_presigned_download_url(
        self,
        *,
        requesting_user_id: uuid.UUID,
        object_key: str,
        expires_in_seconds: int | None = None,
    ) -> tuple[str, int]:
        assert_user_owns_object_key(requesting_user_id, object_key)
        if object_key not in self._objects:
            raise AppError(
                code="OBJECT_NOT_FOUND",
                message="İstenen görsel nesnesi bulunamadı.",
                status_code=404,
            )
        ttl = expires_in_seconds or settings.s3_presigned_ttl_seconds
        exp_ts = int(time.time()) + ttl
        sig = hmac_digest("presigned_get", f"{self.bucket_name}:{object_key}:{exp_ts}:{ttl}")
        encoded_key = quote(object_key, safe="/")
        url = (
            f"https://private.styloai.internal/{self.bucket_name}/{encoded_key}"
            f"?X-Amz-Expires={ttl}&X-Stylo-ExpiresAt={exp_ts}&X-Stylo-Signature={sig}"
        )
        return url, ttl

    async def delete_object(self, object_key: str) -> None:
        self._objects.pop(object_key, None)

    async def delete_prefix(self, prefix: str) -> int:
        matching = [k for k in self._objects if k.startswith(prefix)]
        for key in matching:
            self._objects.pop(key, None)
        return len(matching)

    async def check_health(self) -> bool:
        return True

    def get_raw_encrypted_blob(self, object_key: str) -> StoredEncryptedBlob | None:
        return self._objects.get(object_key)

    def read_decrypted_for_owner(self, user_id: uuid.UUID, object_key: str) -> bytes:
        assert_user_owns_object_key(user_id, object_key)
        blob = self._objects.get(object_key)
        if blob is None:
            raise KeyError(object_key)
        return self._fernet.decrypt(blob.ciphertext)


class S3PrivateObjectStorage:
    """Private S3/R2/MinIO bucket adapter enforcing SSE and 15-minute presigned URLs."""

    def __init__(self) -> None:
        import boto3  # type: ignore[import-untyped]
        from botocore.config import Config  # type: ignore[import-untyped]

        self.bucket_name = settings.s3_bucket_name
        self._client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url,
            aws_access_key_id=settings.s3_access_key,
            aws_secret_access_key=settings.s3_secret_key,
            region_name=settings.s3_region,
            config=Config(signature_version="s3v4"),
        )

    async def put_private_object(
        self,
        *,
        object_key: str,
        data: bytes,
        content_type: str = "image/webp",
    ) -> None:
        def _put() -> None:
            kwargs: dict[str, Any] = {
                "Bucket": self.bucket_name,
                "Key": object_key,
                "Body": data,
                "ContentType": content_type,
            }
            if settings.s3_sse_mode:
                kwargs["ServerSideEncryption"] = settings.s3_sse_mode
            self._client.put_object(**kwargs)

        await asyncio.to_thread(_put)

    async def object_exists(self, object_key: str) -> bool:
        from botocore.exceptions import ClientError  # type: ignore[import-untyped]

        def _head() -> bool:
            try:
                self._client.head_object(Bucket=self.bucket_name, Key=object_key)
                return True
            except ClientError:
                return False

        return await asyncio.to_thread(_head)

    async def check_health(self) -> bool:
        from botocore.exceptions import BotoCoreError, ClientError  # type: ignore[import-untyped]

        def _head_bucket() -> bool:
            try:
                self._client.head_bucket(Bucket=self.bucket_name)
                return True
            except (ClientError, BotoCoreError):
                return False

        return await asyncio.to_thread(_head_bucket)

    async def get_private_object_bytes(
        self,
        *,
        requesting_user_id: uuid.UUID,
        object_key: str,
    ) -> bytes:
        from botocore.exceptions import ClientError  # type: ignore[import-untyped]

        assert_user_owns_object_key(requesting_user_id, object_key)

        def _get() -> bytes:
            try:
                resp = self._client.get_object(Bucket=self.bucket_name, Key=object_key)
                body = resp["Body"].read()
                return bytes(body)
            except ClientError as exc:
                raise AppError(
                    code="OBJECT_NOT_FOUND",
                    message="İstenen görsel nesnesi bulunamadı.",
                    status_code=404,
                ) from exc

        return await asyncio.to_thread(_get)

    async def create_presigned_download_url(
        self,
        *,
        requesting_user_id: uuid.UUID,
        object_key: str,
        expires_in_seconds: int | None = None,
    ) -> tuple[str, int]:
        assert_user_owns_object_key(requesting_user_id, object_key)
        if not await self.object_exists(object_key):
            raise AppError(
                code="OBJECT_NOT_FOUND",
                message="İstenen görsel nesnesi bulunamadı.",
                status_code=404,
            )
        ttl = expires_in_seconds or settings.s3_presigned_ttl_seconds

        def _sign() -> str:
            return str(
                self._client.generate_presigned_url(
                    ClientMethod="get_object",
                    Params={"Bucket": self.bucket_name, "Key": object_key},
                    ExpiresIn=ttl,
                )
            )

        signed_url = await asyncio.to_thread(_sign)
        return signed_url, ttl

    async def delete_object(self, object_key: str) -> None:
        await asyncio.to_thread(
            self._client.delete_object,
            Bucket=self.bucket_name,
            Key=object_key,
        )

    async def delete_prefix(self, prefix: str) -> int:
        def _purge_prefix() -> int:
            deleted = 0
            continuation: str | None = None
            while True:
                list_kwargs: dict[str, Any] = {
                    "Bucket": self.bucket_name,
                    "Prefix": prefix,
                }
                if continuation:
                    list_kwargs["ContinuationToken"] = continuation
                resp = self._client.list_objects_v2(**list_kwargs)
                contents = resp.get("Contents") or []
                if contents:
                    objs = [{"Key": item["Key"]} for item in contents]
                    self._client.delete_objects(
                        Bucket=self.bucket_name,
                        Delete={"Objects": objs, "Quiet": True},
                    )
                    deleted += len(objs)
                if not resp.get("IsTruncated"):
                    break
                continuation = resp.get("NextContinuationToken")
            return deleted

        return await asyncio.to_thread(_purge_prefix)


class PhotoArtifactCache(Protocol):
    async def get_entry(self, key: str) -> str | None: ...

    async def set_entry(self, key: str, value: str, *, ttl_seconds: int) -> None: ...

    async def invalidate_user(self, user_id: uuid.UUID) -> int: ...


class InMemoryPhotoArtifactCache:
    """In-memory cache tracking user photo presigned metadata and VTON derivative cache keys."""

    def __init__(self) -> None:
        self._entries: dict[str, tuple[str, float]] = {}

    async def get_entry(self, key: str) -> str | None:
        item = self._entries.get(key)
        if item is None:
            return None
        val, exp = item
        if time.monotonic() >= exp:
            self._entries.pop(key, None)
            return None
        return val

    async def set_entry(self, key: str, value: str, *, ttl_seconds: int) -> None:
        self._entries[key] = (value, time.monotonic() + ttl_seconds)

    async def invalidate_user(self, user_id: uuid.UUID) -> int:
        prefixes = (f"photo:{user_id}:", f"vton:{user_id}:")
        to_remove = [k for k in self._entries if k.startswith(prefixes)]
        for key in to_remove:
            self._entries.pop(key, None)
        return len(to_remove)


class RedisPhotoArtifactCache:
    def __init__(self, redis_url: str) -> None:
        self._redis = Redis.from_url(redis_url, decode_responses=True)

    async def get_entry(self, key: str) -> str | None:
        val = await self._redis.get(key)
        return str(val) if val is not None else None

    async def set_entry(self, key: str, value: str, *, ttl_seconds: int) -> None:
        await self._redis.set(key, value, ex=ttl_seconds)

    async def invalidate_user(self, user_id: uuid.UUID) -> int:
        deleted = 0
        try:
            for pattern in (f"photo:{user_id}:*", f"vton:{user_id}:*"):
                keys = [k async for k in self._redis.scan_iter(match=pattern)]
                if keys:
                    deleted += int(await self._redis.delete(*keys))
        except RedisError:
            return 0
        return deleted


_memory_storage = EncryptedMemoryObjectStorage()
_s3_storage: S3PrivateObjectStorage | None = None
_memory_cache = InMemoryPhotoArtifactCache()
_redis_cache: RedisPhotoArtifactCache | None = None


def get_object_storage() -> ObjectStorage:
    global _s3_storage
    if settings.storage_backend == "s3" or settings.app_env == "production":
        if _s3_storage is None:
            _s3_storage = S3PrivateObjectStorage()
        return _s3_storage
    return _memory_storage


def get_photo_cache() -> PhotoArtifactCache:
    global _redis_cache
    if settings.redis_url.startswith("memory://") or settings.app_env == "test":
        return _memory_cache
    if _redis_cache is None:
        _redis_cache = RedisPhotoArtifactCache(settings.redis_url)
    return _redis_cache


async def purge_user_photo_and_derivatives(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    storage: ObjectStorage,
    cache: PhotoArtifactCache,
) -> bool:
    """Delete body_photos DB record, private bucket objects/VTON derivatives, and cache."""
    existing = (
        await session.execute(select(BodyPhoto).where(BodyPhoto.user_id == user_id))
    ).scalar_one_or_none()

    await storage.delete_prefix(user_object_prefix(user_id))
    await storage.delete_prefix(user_tryon_object_prefix(user_id))
    await cache.invalidate_user(user_id)
    await session.execute(delete(TryOnJob).where(TryOnJob.user_id == user_id))

    if existing is not None:
        await session.execute(delete(BodyPhoto).where(BodyPhoto.user_id == user_id))
        return True
    return False
