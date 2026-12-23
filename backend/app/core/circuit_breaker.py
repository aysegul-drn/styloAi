"""F11-4: Async Circuit Breaker (closed -> open -> half_open) for external AI providers."""

import asyncio
import time
from dataclasses import dataclass
from typing import Literal

from app.core.config import settings

CircuitState = Literal["closed", "open", "half_open"]


class CircuitBreakerOpenError(Exception):
    """Raised when an external provider circuit is open and calls are short-circuited."""

    def __init__(self, name: str, retry_after_seconds: float) -> None:
        self.name = name
        self.retry_after_seconds = max(0.0, retry_after_seconds)
        super().__init__(
            f"Circuit breaker '{name}' is open (retry in {self.retry_after_seconds:.1f}s)"
        )


@dataclass(frozen=True)
class CircuitBreakerSnapshot:
    name: str
    state: CircuitState
    failure_count: int
    opened_at_monotonic: float | None
    half_open_in_flight: int


class AsyncCircuitBreaker:
    """Thread/async-safe circuit breaker guarding external Vision/LLM and VTON providers."""

    def __init__(
        self,
        name: str,
        *,
        failure_threshold: int | None = None,
        recovery_timeout_seconds: float | None = None,
        half_open_max_calls: int | None = None,
    ) -> None:
        self.name = name
        self._failure_threshold = (
            settings.circuit_breaker_failure_threshold
            if failure_threshold is None
            else max(1, failure_threshold)
        )
        self._recovery_timeout = (
            settings.circuit_breaker_recovery_timeout_seconds
            if recovery_timeout_seconds is None
            else max(0.1, recovery_timeout_seconds)
        )
        self._half_open_max_calls = (
            settings.circuit_breaker_half_open_max_calls
            if half_open_max_calls is None
            else max(1, half_open_max_calls)
        )
        self._lock = asyncio.Lock()
        self._state: CircuitState = "closed"
        self._failure_count = 0
        self._opened_at: float | None = None
        self._half_open_in_flight = 0
        self._half_open_successes = 0

    def _evaluate_state_unlocked(self, now: float) -> CircuitState:
        if self._state == "open" and self._opened_at is not None:
            if (now - self._opened_at) >= self._recovery_timeout:
                self._state = "half_open"
                self._half_open_in_flight = 0
                self._half_open_successes = 0
        return self._state

    @property
    def state(self) -> CircuitState:
        return self._evaluate_state_unlocked(time.monotonic())

    async def before_call(self) -> None:
        """Check if call is allowed; transitions open -> half_open after recovery timeout."""
        async with self._lock:
            now = time.monotonic()
            current = self._evaluate_state_unlocked(now)
            if current == "open":
                elapsed = now - (self._opened_at or now)
                raise CircuitBreakerOpenError(
                    self.name,
                    retry_after_seconds=self._recovery_timeout - elapsed,
                )
            if current == "half_open":
                if self._half_open_in_flight >= self._half_open_max_calls:
                    raise CircuitBreakerOpenError(self.name, retry_after_seconds=1.0)
                self._half_open_in_flight += 1

    async def record_success(self) -> None:
        """Record a successful upstream call; closes half-open circuit after probe threshold."""
        async with self._lock:
            if self._state == "half_open":
                self._half_open_in_flight = max(0, self._half_open_in_flight - 1)
                self._half_open_successes += 1
                if self._half_open_successes >= self._half_open_max_calls:
                    self._state = "closed"
                    self._failure_count = 0
                    self._opened_at = None
                    self._half_open_successes = 0
            else:
                self._state = "closed"
                self._failure_count = 0
                self._opened_at = None

    async def record_failure(self) -> None:
        """Record a transient failure/timeout; trips circuit to open when threshold is reached."""
        async with self._lock:
            now = time.monotonic()
            if self._state == "half_open":
                self._half_open_in_flight = max(0, self._half_open_in_flight - 1)
                self._state = "open"
                self._opened_at = now
                self._half_open_successes = 0
                self._failure_count = self._failure_threshold
                return

            self._failure_count += 1
            if self._failure_count >= self._failure_threshold:
                self._state = "open"
                self._opened_at = now

    async def reset(self) -> None:
        """Reset circuit to closed state (primarily for tests/admin recovery)."""
        async with self._lock:
            self._state = "closed"
            self._failure_count = 0
            self._opened_at = None
            self._half_open_in_flight = 0
            self._half_open_successes = 0

    def snapshot(self) -> CircuitBreakerSnapshot:
        return CircuitBreakerSnapshot(
            name=self.name,
            state=self.state,
            failure_count=self._failure_count,
            opened_at_monotonic=self._opened_at,
            half_open_in_flight=self._half_open_in_flight,
        )


_REGISTRY: dict[str, AsyncCircuitBreaker] = {}


def get_circuit_breaker(name: str) -> AsyncCircuitBreaker:
    breaker = _REGISTRY.get(name)
    if breaker is None:
        breaker = AsyncCircuitBreaker(name)
        _REGISTRY[name] = breaker
    return breaker


def get_all_circuit_breaker_snapshots() -> dict[str, CircuitBreakerSnapshot]:
    return {name: breaker.snapshot() for name, breaker in _REGISTRY.items()}


async def reset_all_circuit_breakers() -> None:
    for breaker in _REGISTRY.values():
        await breaker.reset()
