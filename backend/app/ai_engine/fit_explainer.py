"""F5-3: LLM fit explanation synthesizer with 4s timeout, circuit breaker, and fallback."""

import json
import time
from typing import Any, Literal, Protocol

import httpx
from pydantic import ValidationError

from app.ai_engine.client import load_prompt
from app.core.circuit_breaker import CircuitBreakerOpenError, get_circuit_breaker
from app.core.config import settings
from app.core.http_client import get_http_client
from app.schemas.fit import FitExplanation
from app.services.cost_telemetry import get_cost_telemetry_service
from app.services.fit.fallback_formatter import build_fallback_explanation
from app.services.fit.fit_engine import FitResult
from app.services.fit.tone_guard import is_explanation_tone_safe

FIT_PROMPT_VERSION = "fit_explanation_v1"
FIT_LLM_TIMEOUT_SECONDS = 4.0


def build_engine_summary_payload(fit_result: FitResult) -> dict[str, Any]:
    """Build compact non-PII JSON summary of deterministic fit engine output."""
    return {
        "canonical_category": fit_result.canonical_category,
        "sub_type": fit_result.sub_type,
        "recommended_size": fit_result.recommended_size,
        "alternative_size": fit_result.alternative_size,
        "alternative_reason_code": fit_result.alternative_reason_code,
        "score": fit_result.score,
        "is_estimated_chart": fit_result.is_estimated_chart,
        "region_labels": fit_result.region_labels,
        "deltas_cm": fit_result.deltas_cm,
        "warning_codes": list(fit_result.warning_codes),
        "hem_class": fit_result.hem_class,
    }


class FitExplanationClient(Protocol):
    async def synthesize(self, summary_payload: dict[str, Any]) -> FitExplanation: ...


class OpenAICompatibleFitExplanationClient:
    def __init__(
        self,
        api_key: str,
        model: str,
        timeout_seconds: float = FIT_LLM_TIMEOUT_SECONDS,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._timeout_seconds = timeout_seconds

    async def synthesize(self, summary_payload: dict[str, Any]) -> FitExplanation:
        prompt = load_prompt(f"{FIT_PROMPT_VERSION}.md")
        client = get_http_client()
        response = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self._model,
                "temperature": 0.2,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": prompt},
                    {
                        "role": "user",
                        "content": json.dumps(summary_payload, ensure_ascii=False),
                    },
                ],
            },
            timeout=self._timeout_seconds,
        )
        response.raise_for_status()
        body = response.json()
        raw_content = body["choices"][0]["message"]["content"]
        parsed = json.loads(raw_content)
        usage = body.get("usage") or {}
        await get_cost_telemetry_service().record_usage(
            provider="fit_llm",
            operation="fit_explanation",
            input_tokens=int(usage.get("prompt_tokens", 0)),
            output_tokens=int(usage.get("completion_tokens", 0)),
        )
        return FitExplanation.model_validate(parsed)


class FitExplanationService:
    """Wraps an optional LLM client with tone guard and deterministic fallback."""

    def __init__(self, llm_client: FitExplanationClient | None = None) -> None:
        self._llm_client = llm_client

    async def generate(
        self, fit_result: FitResult
    ) -> tuple[FitExplanation, Literal["llm", "fallback"], str]:
        if self._llm_client is not None:
            breaker = get_circuit_breaker("fit_llm")
            summary = build_engine_summary_payload(fit_result)
            started = time.monotonic()
            try:
                await breaker.before_call()
                explanation = await self._llm_client.synthesize(summary)
                await breaker.record_success()
                if is_explanation_tone_safe(explanation):
                    await get_cost_telemetry_service().record_usage(
                        provider="fit_llm",
                        operation="fit_explanation_total",
                        duration_ms=(time.monotonic() - started) * 1000.0,
                        cache_hit=False,
                    )
                    return explanation, "llm", FIT_PROMPT_VERSION
            except CircuitBreakerOpenError:
                pass
            except (
                httpx.HTTPError,
                TimeoutError,
                json.JSONDecodeError,
                ValidationError,
                KeyError,
                TypeError,
                ValueError,
            ):
                await breaker.record_failure()
        return build_fallback_explanation(fit_result), "fallback", FIT_PROMPT_VERSION


def get_fit_explanation_service() -> FitExplanationService:
    if not settings.ai_api_key:
        return FitExplanationService(llm_client=None)
    return FitExplanationService(
        llm_client=OpenAICompatibleFitExplanationClient(
            api_key=settings.ai_api_key,
            model=settings.ai_model,
            timeout_seconds=FIT_LLM_TIMEOUT_SECONDS,
        )
    )
