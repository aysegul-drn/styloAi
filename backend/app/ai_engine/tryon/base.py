"""F6-1: Commercial-licensed Virtual Try-On (VTON) provider abstraction.

License compliance invariant:
- NEVER deploy CC BY-NC-SA weights (e.g. raw IDM-VTON checkpoints) for commercial use.
- Production uses `FalFashnManagedTryOnProvider` (`fal-ai/fashn/tryon/v1.5`), a commercially
  licensed managed VTON API.
- Privacy invariant: NEVER log person image bytes or expose public URLs; person/garment
  images are transmitted over HTTPS as ephemeral base64 data URIs.
"""

import asyncio
import base64
import io
import uuid
from dataclasses import dataclass, field
from typing import Literal, Protocol

import httpx
from PIL import Image

from app.core.config import settings
from app.schemas.tryon import GarmentCategory

ProviderJobStatus = Literal["pending", "processing", "succeeded", "failed", "cancelled"]

_FASHN_CATEGORY_MAP: dict[GarmentCategory, str] = {
    "upper_body": "tops",
    "lower_body": "bottoms",
    "dresses": "one-pieces",
}


class TryOnProviderError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class TryOnProviderTransientError(TryOnProviderError):
    """5xx, 429, or network timeout eligible for exponential-backoff single retry."""


class TryOnProviderPermanentError(TryOnProviderError):
    """Non-retryable 4xx validation or content safety error from upstream provider."""


@dataclass(frozen=True)
class TryOnSubmission:
    job_id: uuid.UUID
    person_image_bytes: bytes
    garment_image_bytes: bytes
    garment_category: GarmentCategory


@dataclass(frozen=True)
class TryOnSubmitReceipt:
    provider_job_id: str
    provider_name: str


@dataclass(frozen=True)
class TryOnProviderResult:
    status: ProviderJobStatus
    result_image_bytes: bytes | None = None
    cost_units: int = 0
    error_code: str | None = None


class TryOnProvider(Protocol):
    provider_name: str
    commercial_license_verified: bool

    async def submit_tryon(self, submission: TryOnSubmission) -> TryOnSubmitReceipt: ...

    async def fetch_result(self, provider_job_id: str) -> TryOnProviderResult: ...

    async def cancel_tryon(self, provider_job_id: str) -> bool: ...


def _to_webp_data_uri(webp_bytes: bytes) -> str:
    encoded = base64.b64encode(webp_bytes).decode("ascii")
    return f"data:image/webp;base64,{encoded}"


class FalFashnManagedTryOnProvider:
    """Managed commercial VTON adapter wrapping fal.ai FASHN Virtual Try-On v1.5 Queue API."""

    provider_name: str = "fal_fashn_v1_5"
    commercial_license_verified: bool = True

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        request_timeout_seconds: float = 20.0,
    ) -> None:
        self._api_key = (api_key if api_key is not None else settings.tryon_api_key).strip()
        self._base_url = (
            base_url if base_url is not None else settings.tryon_api_base_url
        ).rstrip("/")
        self._transport = transport
        self._timeout = request_timeout_seconds

    def _headers(self) -> dict[str, str]:
        if not self._api_key:
            raise TryOnProviderPermanentError(
                "TRYON_PROVIDER_MISCONFIGURED",
                "Managed VTON API key is not configured.",
            )
        return {
            "Authorization": f"Key {self._api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    async def submit_tryon(self, submission: TryOnSubmission) -> TryOnSubmitReceipt:
        payload = {
            "model_image": _to_webp_data_uri(submission.person_image_bytes),
            "garment_image": _to_webp_data_uri(submission.garment_image_bytes),
            "category": _FASHN_CATEGORY_MAP[submission.garment_category],
            "mode": "balanced",
            "output_format": "webp",
        }
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(self._timeout),
                transport=self._transport,
            ) as client:
                resp = await client.post(self._base_url, headers=self._headers(), json=payload)
        except (httpx.TimeoutException, httpx.NetworkError) as exc:
            raise TryOnProviderTransientError(
                "PROVIDER_NETWORK_TIMEOUT",
                "Managed VTON submit request timed out.",
            ) from exc

        if resp.status_code == 429 or resp.status_code >= 500:
            raise TryOnProviderTransientError(
                f"PROVIDER_HTTP_{resp.status_code}",
                f"Managed VTON provider temporary failure ({resp.status_code}).",
            )
        if resp.status_code >= 400:
            raise TryOnProviderPermanentError(
                "PROVIDER_REJECTED_INPUT",
                f"Managed VTON provider rejected request ({resp.status_code}).",
            )

        body = resp.json()
        request_id = str(body.get("request_id") or "").strip()
        if not request_id:
            raise TryOnProviderTransientError(
                "PROVIDER_INVALID_RESPONSE",
                "Managed VTON provider omitted request_id.",
            )
        return TryOnSubmitReceipt(
            provider_job_id=request_id,
            provider_name=self.provider_name,
        )

    async def fetch_result(self, provider_job_id: str) -> TryOnProviderResult:
        status_url = f"{self._base_url}/requests/{provider_job_id}/status"
        result_url = f"{self._base_url}/requests/{provider_job_id}"
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(self._timeout),
                transport=self._transport,
            ) as client:
                status_resp = await client.get(status_url, headers=self._headers())
                if status_resp.status_code == 429 or status_resp.status_code >= 500:
                    raise TryOnProviderTransientError(
                        f"PROVIDER_HTTP_{status_resp.status_code}",
                        "Managed VTON status endpoint returned transient error.",
                    )
                if status_resp.status_code >= 400:
                    raise TryOnProviderPermanentError(
                        "PROVIDER_STATUS_ERROR",
                        f"Managed VTON status lookup failed ({status_resp.status_code}).",
                    )

                status_data = status_resp.json()
                raw_status = str(status_data.get("status") or "").upper()
                if raw_status in {"IN_QUEUE", "PENDING"}:
                    return TryOnProviderResult(status="pending")
                if raw_status in {"IN_PROGRESS", "PROCESSING"}:
                    return TryOnProviderResult(status="processing")
                if raw_status in {"CANCELLED", "CANCELED"}:
                    return TryOnProviderResult(status="cancelled", error_code="TRYON_CANCELLED")
                if raw_status != "COMPLETED":
                    return TryOnProviderResult(
                        status="failed",
                        error_code="PROVIDER_GENERATION_FAILED",
                    )

                res_resp = await client.get(result_url, headers=self._headers())
                if res_resp.status_code == 429 or res_resp.status_code >= 500:
                    raise TryOnProviderTransientError(
                        f"PROVIDER_HTTP_{res_resp.status_code}",
                        "Managed VTON result endpoint returned transient error.",
                    )
                if res_resp.status_code >= 400:
                    raise TryOnProviderPermanentError(
                        "PROVIDER_RESULT_ERROR",
                        "Managed VTON result retrieval failed.",
                    )

                res_json = res_resp.json()
                images = res_json.get("images") or []
                first_url = (
                    images[0].get("url")
                    if images and isinstance(images[0], dict)
                    else res_json.get("image", {}).get("url")
                )
                if not first_url or not str(first_url).startswith("https://"):
                    raise TryOnProviderTransientError(
                        "PROVIDER_EMPTY_IMAGE",
                        "Managed VTON completed without valid HTTPS output image.",
                    )

                img_resp = await client.get(str(first_url))
                if img_resp.status_code >= 500 or img_resp.status_code == 429:
                    raise TryOnProviderTransientError(
                        "PROVIDER_ASSET_FETCH_FAILED",
                        "Temporary error downloading VTON output asset.",
                    )
                if img_resp.status_code >= 400:
                    raise TryOnProviderPermanentError(
                        "PROVIDER_ASSET_UNAVAILABLE",
                        "VTON output asset could not be downloaded.",
                    )
                return TryOnProviderResult(
                    status="succeeded",
                    result_image_bytes=bytes(img_resp.content),
                    cost_units=1,
                )
        except (httpx.TimeoutException, httpx.NetworkError) as exc:
            raise TryOnProviderTransientError(
                "PROVIDER_NETWORK_TIMEOUT",
                "Managed VTON fetch request timed out.",
            ) from exc

    async def cancel_tryon(self, provider_job_id: str) -> bool:
        cancel_url = f"{self._base_url}/requests/{provider_job_id}/cancel"
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(10.0),
                transport=self._transport,
            ) as client:
                resp = await client.put(cancel_url, headers=self._headers())
                return resp.status_code < 400
        except httpx.HTTPError:
            return False


@dataclass
class _FakeJobRecord:
    submission: TryOnSubmission
    polls: int = 0
    cancelled: bool = False
    result_bytes: bytes | None = None


@dataclass
class FakeTryOnProvider:
    """Deterministic offline VTON provider for development and Faz 6 integration tests."""

    provider_name: str = "fake_vton"
    commercial_license_verified: bool = True
    poll_steps_before_ready: int = 1
    simulated_delay_seconds: float = 0.01
    transient_submit_failures: int = 0
    transient_fetch_failures: int = 0
    permanent_failure_code: str | None = None

    submit_calls: int = field(default=0, init=False)
    fetch_calls: int = field(default=0, init=False)
    cancelled_job_ids: list[str] = field(default_factory=list, init=False)
    _jobs: dict[str, _FakeJobRecord] = field(default_factory=dict, init=False)

    async def submit_tryon(self, submission: TryOnSubmission) -> TryOnSubmitReceipt:
        self.submit_calls += 1
        if self.simulated_delay_seconds > 0:
            await asyncio.sleep(self.simulated_delay_seconds)

        if self.transient_submit_failures > 0:
            self.transient_submit_failures -= 1
            raise TryOnProviderTransientError(
                "PROVIDER_HTTP_503",
                "Simulated upstream 503 during submit_tryon.",
            )

        if self.permanent_failure_code is not None:
            raise TryOnProviderPermanentError(
                self.permanent_failure_code,
                "Simulated permanent provider error.",
            )

        provider_job_id = f"fake_{submission.job_id.hex[:16]}_{self.submit_calls}"
        synthesized = await asyncio.to_thread(
            _synthesize_fake_tryon_webp,
            submission.person_image_bytes,
            submission.garment_image_bytes,
            submission.garment_category,
        )
        self._jobs[provider_job_id] = _FakeJobRecord(
            submission=submission,
            result_bytes=synthesized,
        )
        return TryOnSubmitReceipt(
            provider_job_id=provider_job_id,
            provider_name=self.provider_name,
        )

    async def fetch_result(self, provider_job_id: str) -> TryOnProviderResult:
        self.fetch_calls += 1
        if self.simulated_delay_seconds > 0:
            await asyncio.sleep(self.simulated_delay_seconds)

        if self.transient_fetch_failures > 0:
            self.transient_fetch_failures -= 1
            raise TryOnProviderTransientError(
                "PROVIDER_NETWORK_TIMEOUT",
                "Simulated transient network timeout during fetch_result.",
            )

        record = self._jobs.get(provider_job_id)
        if record is None:
            raise TryOnProviderPermanentError(
                "PROVIDER_JOB_NOT_FOUND",
                "Unknown fake provider job ID.",
            )
        if record.cancelled:
            return TryOnProviderResult(status="cancelled", error_code="TRYON_CANCELLED")

        record.polls += 1
        if record.polls <= self.poll_steps_before_ready:
            return TryOnProviderResult(status="processing")

        return TryOnProviderResult(
            status="succeeded",
            result_image_bytes=record.result_bytes,
            cost_units=1,
        )

    async def cancel_tryon(self, provider_job_id: str) -> bool:
        self.cancelled_job_ids.append(provider_job_id)
        record = self._jobs.get(provider_job_id)
        if record is not None:
            record.cancelled = True
            return True
        return False


def _synthesize_fake_tryon_webp(
    person_bytes: bytes,
    garment_bytes: bytes,
    category: GarmentCategory,
) -> bytes:
    with Image.open(io.BytesIO(person_bytes)) as person_img:
        canvas = person_img.convert("RGB").copy()

    with Image.open(io.BytesIO(garment_bytes)) as garment_img:
        garment = garment_img.convert("RGB")

    cw, ch = canvas.size
    target_w = max(48, int(cw * 0.45))
    target_h = max(48, int(ch * (0.55 if category == "dresses" else 0.32)))
    garment_resized = garment.resize((target_w, target_h), Image.Resampling.LANCZOS)

    x_offset = max(0, (cw - target_w) // 2)
    if category == "upper_body":
        y_offset = max(0, int(ch * 0.20))
    elif category == "lower_body":
        y_offset = max(0, int(ch * 0.50))
    else:
        y_offset = max(0, int(ch * 0.22))

    canvas.paste(garment_resized, (x_offset, min(y_offset, max(0, ch - target_h))))
    out = io.BytesIO()
    canvas.save(out, format="WEBP", quality=86, method=4)
    return out.getvalue()


_default_fake_provider = FakeTryOnProvider()


def get_tryon_provider() -> TryOnProvider:
    if settings.tryon_provider == "fal_fashn" and settings.tryon_api_key:
        return FalFashnManagedTryOnProvider()
    return _default_fake_provider
