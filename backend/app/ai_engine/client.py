import base64
import json
import time
from pathlib import Path
from typing import Protocol

import httpx
from pydantic import ValidationError

from app.core.circuit_breaker import CircuitBreakerOpenError, get_circuit_breaker
from app.core.config import settings
from app.core.errors import AppError
from app.core.http_client import get_http_client
from app.schemas.product import ParsedProductPayload
from app.services.cost_telemetry import get_cost_telemetry_service

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"


def load_prompt(name: str) -> str:
    path = PROMPTS_DIR / name
    return path.read_text(encoding="utf-8")


class ProductAIExtractor(Protocol):
    async def extract_from_text(self, page_text: str, url: str) -> ParsedProductPayload: ...

    async def extract_from_screenshot(self, image_bytes: bytes) -> ParsedProductPayload: ...


class HeuristicProductAIExtractor:
    """Deterministic offline extractor used in dev/test when no external AI key is configured."""

    async def extract_from_text(self, page_text: str, url: str) -> ParsedProductPayload:
        cleaned = " ".join(page_text.split())
        title = cleaned[:120].strip() or "Bilinmeyen Ürün"
        return ParsedProductPayload(
            title=title,
            category="ust",
            source="link_llm",
            confidence=0.55,
        )

    async def extract_from_screenshot(self, image_bytes: bytes) -> ParsedProductPayload:
        # Low-confidence placeholder so user confirmation flow is exercised in offline dev/test
        return ParsedProductPayload(
            title="Ekran Görüntüsü Ürünü",
            category="ust",
            source="screenshot_vision",
            confidence=0.5,
        )


class OpenAICompatibleProductExtractor:
    """Single-call JSON extractor with schema validation and 1 retry."""

    def __init__(self, api_key: str, model: str) -> None:
        self._api_key = api_key
        self._model = model

    async def _call_chat_json(self, messages: list[dict[str, object]]) -> str:
        breaker = get_circuit_breaker("vision_llm")
        try:
            await breaker.before_call()
        except CircuitBreakerOpenError as exc:
            raise AppError(
                code="AI_PROVIDER_TEMPORARILY_UNAVAILABLE",
                message="Ürün çözümleme yapay zekâ servisi geçici olarak kullanılamıyor.",
                status_code=503,
            ) from exc

        started = time.monotonic()
        client = get_http_client()
        try:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self._model,
                    "temperature": 0.1,
                    "response_format": {"type": "json_object"},
                    "messages": messages,
                },
                timeout=15.0,
            )
        except (httpx.TimeoutException, httpx.NetworkError) as exc:
            await breaker.record_failure()
            raise AppError(
                code="AI_EXTRACTION_FAILED",
                message="Ürün çözümleme servisi şu anda yanıt veremiyor.",
                status_code=502,
            ) from exc

        if response.status_code >= 500 or response.status_code == 429:
            await breaker.record_failure()
            raise AppError(
                code="AI_EXTRACTION_FAILED",
                message="Ürün çözümleme servisi şu anda yanıt veremiyor.",
                status_code=502,
            )
        if response.status_code >= 400:
            raise AppError(
                code="AI_EXTRACTION_FAILED",
                message="Ürün çözümleme servisi şu anda yanıt veremiyor.",
                status_code=502,
            )

        await breaker.record_success()
        data = response.json()
        usage = data.get("usage") or {}
        await get_cost_telemetry_service().record_usage(
            provider="vision_llm",
            operation="product_extract",
            duration_ms=(time.monotonic() - started) * 1000.0,
            cache_hit=False,
            input_tokens=int(usage.get("prompt_tokens", 0)),
            output_tokens=int(usage.get("completion_tokens", 0)),
        )
        return str(data["choices"][0]["message"]["content"])

    async def _validate_with_single_retry(
        self,
        messages: list[dict[str, object]],
        expected_source: str,
    ) -> ParsedProductPayload:
        last_error = ""
        for attempt in range(2):
            attempt_messages = list(messages)
            if attempt == 1:
                attempt_messages.append(
                    {
                        "role": "user",
                        "content": (
                            f"Previous JSON failed validation ({last_error}). "
                            "Return ONLY valid JSON matching the exact schema."
                        ),
                    }
                )
            raw = await self._call_chat_json(attempt_messages)
            try:
                parsed = json.loads(raw)
                parsed["source"] = expected_source
                return ParsedProductPayload.model_validate(parsed)
            except (json.JSONDecodeError, ValidationError, TypeError) as exc:
                last_error = str(exc)[:200]
        raise AppError(
            code="AI_SCHEMA_INVALID",
            message="Ürün bilgileri çözümlenemedi, lütfen tekrar deneyin.",
            status_code=422,
        )

    async def extract_from_text(self, page_text: str, url: str) -> ParsedProductPayload:
        prompt = load_prompt("parse_link_v1.md")
        messages: list[dict[str, object]] = [
            {"role": "system", "content": prompt},
            {
                "role": "user",
                "content": f"URL: {url}\nText:\n{page_text[:4000]}",
            },
        ]
        return await self._validate_with_single_retry(messages, "link_llm")

    async def extract_from_screenshot(self, image_bytes: bytes) -> ParsedProductPayload:
        prompt = load_prompt("parse_screenshot_v1.md")
        b64 = base64.b64encode(image_bytes).decode("ascii")
        messages: list[dict[str, object]] = [
            {"role": "system", "content": prompt},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Extract product JSON from this screenshot."},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/webp;base64,{b64}"},
                    },
                ],
            },
        ]
        return await self._validate_with_single_retry(messages, "screenshot_vision")


def get_product_ai_extractor() -> ProductAIExtractor:
    if settings.ai_provider == "openai" and settings.ai_api_key:
        return OpenAICompatibleProductExtractor(
            api_key=settings.ai_api_key,
            model=settings.ai_model,
        )
    return HeuristicProductAIExtractor()
