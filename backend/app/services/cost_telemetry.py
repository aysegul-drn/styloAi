"""F11-7 & F11-8: Zero-PII AI/VTON cost telemetry, cache hit ratio, and budget kill-switch."""

import asyncio
import json
import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

import httpx

from app.core.circuit_breaker import get_all_circuit_breaker_snapshots
from app.core.config import settings
from app.core.http_client import get_http_client

logger = logging.getLogger("styloai.cost_telemetry")


@dataclass
class ProviderMetrics:
    provider: str
    calls_total: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    vton_credits: int = 0
    total_duration_ms: float = 0.0
    estimated_cost_usd: float = 0.0

    @property
    def avg_duration_ms(self) -> float:
        if self.calls_total == 0:
            return 0.0
        return round(self.total_duration_ms / self.calls_total, 2)

    @property
    def cache_hit_ratio(self) -> float:
        total = self.cache_hits + self.cache_misses
        if total == 0:
            return 0.0
        return round(self.cache_hits / total, 4)

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "calls_total": self.calls_total,
            "cache_hits": self.cache_hits,
            "cache_misses": self.cache_misses,
            "cache_hit_ratio": self.cache_hit_ratio,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "vton_credits": self.vton_credits,
            "avg_duration_ms": self.avg_duration_ms,
            "estimated_cost_usd": round(self.estimated_cost_usd, 6),
        }


class BudgetAlertNotifier(Protocol):
    async def send_threshold_alert(
        self,
        *,
        period: str,
        ratio: float,
        spent_usd: float,
        limit_usd: float,
    ) -> None: ...


class DefaultBudgetAlertNotifier:
    """Sends zero-PII admin budget warning via structured log and optional webhook."""

    async def send_threshold_alert(
        self,
        *,
        period: str,
        ratio: float,
        spent_usd: float,
        limit_usd: float,
    ) -> None:
        payload = {
            "event": "ai_budget_threshold_alert",
            "period": period,
            "usage_percent": round(ratio * 100.0, 1),
            "spent_usd": round(spent_usd, 4),
            "limit_usd": round(limit_usd, 4),
            "timestamp": datetime.now(UTC).isoformat(),
        }
        logger.warning(json.dumps(payload, ensure_ascii=False))
        if settings.budget_alert_webhook_url:
            try:
                client = get_http_client()
                await client.post(
                    settings.budget_alert_webhook_url,
                    json=payload,
                    timeout=3.0,
                )
            except httpx.HTTPError:
                logger.warning("Failed to deliver budget alert webhook.")


def _day_bucket(now: datetime | None = None) -> str:
    return (now or datetime.now(UTC)).astimezone(UTC).strftime("%Y-%m-%d")


def _month_bucket(now: datetime | None = None) -> str:
    return (now or datetime.now(UTC)).astimezone(UTC).strftime("%Y-%m")


class CostTelemetryService:
    """Collects non-PII AI/VTON cost metrics and enforces daily/monthly budget caps."""

    def __init__(self, notifier: BudgetAlertNotifier | None = None) -> None:
        self._lock = asyncio.Lock()
        self._notifier: BudgetAlertNotifier = notifier or DefaultBudgetAlertNotifier()
        self._daily_providers: dict[str, dict[str, ProviderMetrics]] = {}
        self._monthly_spend_usd: dict[str, float] = {}
        self._alerted_keys: set[str] = set()

    def set_notifier(self, notifier: BudgetAlertNotifier) -> None:
        self._notifier = notifier

    async def reset(self) -> None:
        async with self._lock:
            self._daily_providers.clear()
            self._monthly_spend_usd.clear()
            self._alerted_keys.clear()

    def _compute_cost_usd(
        self,
        *,
        input_tokens: int,
        output_tokens: int,
        vton_credits: int,
        explicit_cost_usd: float | None,
    ) -> float:
        if explicit_cost_usd is not None:
            return max(0.0, explicit_cost_usd)
        llm_cost = (
            (max(0, input_tokens) / 1_000_000.0) * settings.ai_llm_input_cost_per_1m_usd
            + (max(0, output_tokens) / 1_000_000.0) * settings.ai_llm_output_cost_per_1m_usd
        )
        vton_cost = max(0, vton_credits) * settings.vton_unit_cost_usd
        return llm_cost + vton_cost

    async def record_usage(
        self,
        *,
        provider: str,
        operation: str,
        duration_ms: float = 0.0,
        cache_hit: bool | None = None,
        input_tokens: int = 0,
        output_tokens: int = 0,
        vton_credits: int = 0,
        explicit_cost_usd: float | None = None,
        now: datetime | None = None,
    ) -> float:
        """Record a non-PII AI/VTON call and emit structured log + threshold alerts."""
        day = _day_bucket(now)
        month = _month_bucket(now)
        cost_usd = self._compute_cost_usd(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            vton_credits=vton_credits,
            explicit_cost_usd=explicit_cost_usd,
        )

        alerts_to_send: list[tuple[str, float, float, float]] = []
        async with self._lock:
            day_map = self._daily_providers.setdefault(day, {})
            metrics = day_map.get(provider)
            if metrics is None:
                metrics = ProviderMetrics(provider=provider)
                day_map[provider] = metrics

            metrics.calls_total += 1
            if cache_hit is True:
                metrics.cache_hits += 1
            elif cache_hit is False:
                metrics.cache_misses += 1
            metrics.input_tokens += max(0, input_tokens)
            metrics.output_tokens += max(0, output_tokens)
            metrics.vton_credits += max(0, vton_credits)
            metrics.total_duration_ms += max(0.0, duration_ms)
            metrics.estimated_cost_usd += cost_usd

            self._monthly_spend_usd[month] = self._monthly_spend_usd.get(month, 0.0) + cost_usd

            daily_total = sum(m.estimated_cost_usd for m in day_map.values())
            monthly_total = self._monthly_spend_usd[month]

            if settings.daily_ai_budget_usd > 0:
                d_ratio = daily_total / settings.daily_ai_budget_usd
                if d_ratio >= 0.80:
                    key = f"daily:{day}:80"
                    if key not in self._alerted_keys:
                        self._alerted_keys.add(key)
                        alerts_to_send.append(
                            ("daily", d_ratio, daily_total, settings.daily_ai_budget_usd)
                        )
                if d_ratio >= 1.0:
                    key = f"daily:{day}:100"
                    if key not in self._alerted_keys:
                        self._alerted_keys.add(key)
                        alerts_to_send.append(
                            ("daily", d_ratio, daily_total, settings.daily_ai_budget_usd)
                        )

            if settings.monthly_ai_budget_usd > 0:
                m_ratio = monthly_total / settings.monthly_ai_budget_usd
                if m_ratio >= 0.80:
                    key = f"monthly:{month}:80"
                    if key not in self._alerted_keys:
                        self._alerted_keys.add(key)
                        alerts_to_send.append(
                            ("monthly", m_ratio, monthly_total, settings.monthly_ai_budget_usd)
                        )

        logger.info(
            json.dumps(
                {
                    "event": "ai_cost_telemetry",
                    "provider": provider,
                    "operation": operation,
                    "cache_hit": cache_hit,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "vton_credits": vton_credits,
                    "duration_ms": round(duration_ms, 2),
                    "estimated_cost_usd": round(cost_usd, 6),
                },
                ensure_ascii=False,
            )
        )

        for period, ratio, spent_usd, limit_usd in alerts_to_send:
            await self._notifier.send_threshold_alert(
                period=period,
                ratio=ratio,
                spent_usd=spent_usd,
                limit_usd=limit_usd,
            )

        return cost_usd

    async def is_vton_kill_switch_active(
        self, now: datetime | None = None
    ) -> tuple[bool, str | None]:
        day = _day_bucket(now)
        month = _month_bucket(now)
        async with self._lock:
            day_map = self._daily_providers.get(day, {})
            daily_total = sum(m.estimated_cost_usd for m in day_map.values())
            monthly_total = self._monthly_spend_usd.get(month, 0.0)

        if settings.daily_ai_budget_usd > 0 and daily_total >= settings.daily_ai_budget_usd:
            return True, "daily"
        if settings.monthly_ai_budget_usd > 0 and monthly_total >= settings.monthly_ai_budget_usd:
            return True, "monthly"
        return False, None

    async def get_summary(self, now: datetime | None = None) -> dict[str, Any]:
        day = _day_bucket(now)
        month = _month_bucket(now)
        async with self._lock:
            day_map = self._daily_providers.get(day, {})
            providers_list = [m.to_dict() for m in day_map.values()]
            daily_total = round(sum(m.estimated_cost_usd for m in day_map.values()), 6)
            monthly_total = round(self._monthly_spend_usd.get(month, 0.0), 6)

        kill_active, kill_period = await self.is_vton_kill_switch_active(now)
        breakers = {
            name: {
                "state": snap.state,
                "failure_count": snap.failure_count,
            }
            for name, snap in get_all_circuit_breaker_snapshots().items()
        }
        return {
            "date_utc": day,
            "month_utc": month,
            "daily_spend_usd": daily_total,
            "daily_budget_usd": settings.daily_ai_budget_usd,
            "monthly_spend_usd": monthly_total,
            "monthly_budget_usd": settings.monthly_ai_budget_usd,
            "kill_switch_active": kill_active,
            "kill_switch_period": kill_period,
            "providers": providers_list,
            "circuit_breakers": breakers,
        }


_cost_telemetry = CostTelemetryService()


def get_cost_telemetry_service() -> CostTelemetryService:
    return _cost_telemetry
