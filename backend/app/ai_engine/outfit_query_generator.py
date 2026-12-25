"""F9-3: LLM Turkish marketplace search query & rationale generator with circuit breaker."""

import json
import time
from typing import Any, Literal, Protocol

import httpx
from pydantic import BaseModel, Field, ValidationError

from app.ai_engine.client import load_prompt
from app.core.circuit_breaker import CircuitBreakerOpenError, get_circuit_breaker
from app.core.config import settings
from app.core.http_client import get_http_client
from app.schemas.outfit import OutfitOccasion, OutfitSeason, OutfitSlot
from app.services.cost_telemetry import get_cost_telemetry_service
from app.services.outfits.color_harmony import SlotColorRecommendation
from app.services.outfits.outfit_rules import SlotRule

OUTFIT_PROMPT_VERSION = "outfit_query_v1"

_OCCASION_LABEL_TR: dict[OutfitOccasion, str] = {
    "casual": "günlük",
    "office": "ofis",
    "evening": "davet",
}


class GeneratedSlotQuery(BaseModel):
    slot: OutfitSlot
    search_query_tr: str = Field(min_length=3, max_length=100)
    rationale_tr: str = Field(min_length=6, max_length=240)


class GeneratedOutfitQueries(BaseModel):
    items: list[GeneratedSlotQuery] = Field(min_length=3, max_length=3)


class OutfitQueryClient(Protocol):
    async def generate_queries(self, payload: dict[str, Any]) -> GeneratedOutfitQueries: ...


class OpenAICompatibleOutfitQueryClient:
    def __init__(
        self,
        api_key: str,
        model: str,
        timeout_seconds: float | None = None,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._timeout_seconds = (
            settings.outfit_llm_timeout_seconds if timeout_seconds is None else timeout_seconds
        )

    async def generate_queries(self, payload: dict[str, Any]) -> GeneratedOutfitQueries:
        prompt = load_prompt(f"{OUTFIT_PROMPT_VERSION}.md")
        client = get_http_client()
        response = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self._model,
                "temperature": 0.3,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
                ],
            },
            timeout=self._timeout_seconds,
        )
        response.raise_for_status()
        body = response.json()
        raw_content = body["choices"][0]["message"]["content"]
        usage = body.get("usage") or {}
        await get_cost_telemetry_service().record_usage(
            provider="outfit_llm",
            operation="outfit_query",
            input_tokens=int(usage.get("prompt_tokens", 0)),
            output_tokens=int(usage.get("completion_tokens", 0)),
        )
        return GeneratedOutfitQueries.model_validate(json.loads(raw_content))


def _clamp_query_words(query: str) -> str:
    words = [w for w in query.strip().split() if w]
    if len(words) > 6:
        words = words[:6]
    return " ".join(words)


def build_fallback_slot_query(
    slot_rule: SlotRule,
    color_rec: SlotColorRecommendation,
    *,
    occasion: OutfitOccasion,
    season: OutfitSeason,
) -> GeneratedSlotQuery:
    """Deterministic Turkish search query & 1-sentence rationale template."""
    primary_color = color_rec.target_colors[0]
    raw_query = f"{primary_color} {slot_rule.fabric_hint_tr} {slot_rule.default_item_noun_tr}"
    query = _clamp_query_words(raw_query)
    occasion_tr = _OCCASION_LABEL_TR[occasion]
    rationale = (
        f"{color_rec.harmony_label_tr} ile {occasion_tr} stilini tamamlayan "
        f"{slot_rule.style_hint_tr} bir {slot_rule.category_label_tr.lower()} seçeneği."
    )
    return GeneratedSlotQuery(
        slot=slot_rule.slot,
        search_query_tr=query,
        rationale_tr=rationale,
    )


def build_outfit_llm_payload(
    *,
    anchor_summary: dict[str, Any],
    slot_rules: list[SlotRule],
    color_recs: dict[OutfitSlot, SlotColorRecommendation],
    occasion: OutfitOccasion,
) -> dict[str, Any]:
    """Strict non-PII payload matching F9-3 prompt contract."""
    return {
        "ana_urun_ozeti": anchor_summary,
        "hedef_yuvalar": [
            {
                "slot": rule.slot,
                "etiket_tr": rule.category_label_tr,
                "kumas_ipucu": rule.fabric_hint_tr,
            }
            for rule in slot_rules
        ],
        "hedef_renkler": {
            rule.slot: {
                "renkler": list(color_recs[rule.slot].target_colors),
                "uyum_etiketi": color_recs[rule.slot].harmony_label_tr,
            }
            for rule in slot_rules
        },
        "ortam": occasion,
    }


class OutfitQueryService:
    def __init__(self, llm_client: OutfitQueryClient | None = None) -> None:
        self._llm_client = llm_client

    async def generate(
        self,
        *,
        anchor_summary: dict[str, Any],
        slot_rules: list[SlotRule],
        color_recs: dict[OutfitSlot, SlotColorRecommendation],
        occasion: OutfitOccasion,
        season: OutfitSeason,
    ) -> tuple[dict[OutfitSlot, GeneratedSlotQuery], Literal["llm", "fallback"]]:
        expected_slots = {rule.slot for rule in slot_rules}
        if self._llm_client is not None:
            breaker = get_circuit_breaker("outfit_llm")
            payload = build_outfit_llm_payload(
                anchor_summary=anchor_summary,
                slot_rules=slot_rules,
                color_recs=color_recs,
                occasion=occasion,
            )
            started = time.monotonic()
            try:
                await breaker.before_call()
                result = await self._llm_client.generate_queries(payload)
                await breaker.record_success()
                mapped = {item.slot: item for item in result.items}
                if set(mapped.keys()) == expected_slots:
                    sanitized: dict[OutfitSlot, GeneratedSlotQuery] = {}
                    for slot, item in mapped.items():
                        q = _clamp_query_words(item.search_query_tr)
                        if len(q.split()) >= 2:
                            sanitized[slot] = GeneratedSlotQuery(
                                slot=slot,
                                search_query_tr=q,
                                rationale_tr=item.rationale_tr.strip(),
                            )
                    if set(sanitized.keys()) == expected_slots:
                        await get_cost_telemetry_service().record_usage(
                            provider="outfit_llm",
                            operation="outfit_query_total",
                            duration_ms=(time.monotonic() - started) * 1000.0,
                            cache_hit=False,
                        )
                        return sanitized, "llm"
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

        fallback_map = {
            rule.slot: build_fallback_slot_query(
                rule,
                color_recs[rule.slot],
                occasion=occasion,
                season=season,
            )
            for rule in slot_rules
        }
        return fallback_map, "fallback"


def get_outfit_query_service() -> OutfitQueryService:
    if not settings.ai_api_key:
        return OutfitQueryService(llm_client=None)
    return OutfitQueryService(
        llm_client=OpenAICompatibleOutfitQueryClient(
            api_key=settings.ai_api_key,
            model=settings.ai_model,
            timeout_seconds=settings.outfit_llm_timeout_seconds,
        )
    )
