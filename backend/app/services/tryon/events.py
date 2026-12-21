"""F6-5 & F6-7: VTON progress event bus (Redis Pub/Sub + history replay + in-memory adapter)."""

import asyncio
import json
import uuid
from collections import defaultdict
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Literal, Protocol

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import settings
from app.schemas.tryon import TryOnJobState

TryOnSseEventType = Literal["stage_changed", "completed", "failed"]


def utc_iso_now() -> str:
    return datetime.now(UTC).isoformat()


@dataclass(frozen=True)
class TryOnProgressEvent:
    event_type: TryOnSseEventType
    job_id: str
    status: TryOnJobState
    stage: TryOnJobState
    result_presigned_url: str | None = None
    expires_in_seconds: int | None = None
    error_code: str | None = None
    timestamp: str = ""

    def to_json(self) -> str:
        payload = asdict(self)
        if not payload["timestamp"]:
            payload["timestamp"] = utc_iso_now()
        return json.dumps(payload, ensure_ascii=False)

    @classmethod
    def from_json(cls, raw: str) -> "TryOnProgressEvent":
        data = json.loads(raw)
        return cls(
            event_type=data["event_type"],
            job_id=data["job_id"],
            status=data["status"],
            stage=data["stage"],
            result_presigned_url=data.get("result_presigned_url"),
            expires_in_seconds=data.get("expires_in_seconds"),
            error_code=data.get("error_code"),
            timestamp=data.get("timestamp") or utc_iso_now(),
        )


def format_sse_frame(event_name: str, data_json: str) -> str:
    return f"event: {event_name}\ndata: {data_json}\n\n"


class EventSubscription(Protocol):
    async def get_next(self, timeout_seconds: float) -> TryOnProgressEvent | None: ...


class TryOnEventBus(Protocol):
    async def publish(self, event: TryOnProgressEvent) -> None: ...

    @asynccontextmanager
    def subscribe(self, job_id: uuid.UUID) -> AsyncIterator[EventSubscription]:
        yield ...  # type: ignore[misc]


class _QueueSubscription:
    def __init__(self, queue: asyncio.Queue[TryOnProgressEvent]) -> None:
        self._queue = queue

    async def get_next(self, timeout_seconds: float) -> TryOnProgressEvent | None:
        try:
            return await asyncio.wait_for(self._queue.get(), timeout=timeout_seconds)
        except TimeoutError:
            return None


class InMemoryTryOnEventBus:
    """In-memory Pub/Sub bus with per-job history replay preventing race conditions on fast jobs."""

    def __init__(self) -> None:
        self._subscribers: dict[str, set[asyncio.Queue[TryOnProgressEvent]]] = defaultdict(set)
        self._history: dict[str, list[TryOnProgressEvent]] = defaultdict(list)

    async def publish(self, event: TryOnProgressEvent) -> None:
        normalized = (
            event
            if event.timestamp
            else TryOnProgressEvent(
                event_type=event.event_type,
                job_id=event.job_id,
                status=event.status,
                stage=event.stage,
                result_presigned_url=event.result_presigned_url,
                expires_in_seconds=event.expires_in_seconds,
                error_code=event.error_code,
                timestamp=utc_iso_now(),
            )
        )
        history = self._history[normalized.job_id]
        history.append(normalized)
        if len(history) > 32:
            del history[:-32]
        for queue in list(self._subscribers.get(normalized.job_id, ())):
            queue.put_nowait(normalized)

    @asynccontextmanager
    async def subscribe(self, job_id: uuid.UUID) -> AsyncIterator[EventSubscription]:
        key = str(job_id)
        queue: asyncio.Queue[TryOnProgressEvent] = asyncio.Queue()
        for past_event in self._history.get(key, ()):
            queue.put_nowait(past_event)
        self._subscribers[key].add(queue)
        try:
            yield _QueueSubscription(queue)
        finally:
            self._subscribers[key].discard(queue)
            if not self._subscribers[key]:
                self._subscribers.pop(key, None)


class _RedisPubSubSubscription:
    def __init__(
        self,
        replay: list[TryOnProgressEvent],
        pubsub: object,
    ) -> None:
        self._replay = list(replay)
        self._seen: set[tuple[str, str, str]] = set()
        self._pubsub = pubsub

    async def get_next(self, timeout_seconds: float) -> TryOnProgressEvent | None:
        while self._replay:
            ev = self._replay.pop(0)
            sig = (ev.event_type, ev.status, ev.stage)
            if sig not in self._seen:
                self._seen.add(sig)
                return ev

        message = await self._pubsub.get_message(  # type: ignore[attr-defined]
            ignore_subscribe_messages=True,
            timeout=timeout_seconds,
        )
        if not message or message.get("type") != "message":
            return None
        raw_data = message.get("data")
        if not raw_data:
            return None
        ev = TryOnProgressEvent.from_json(str(raw_data))
        sig = (ev.event_type, ev.status, ev.stage)
        if sig in self._seen:
            return None
        self._seen.add(sig)
        return ev


class RedisPubSubTryOnEventBus:
    """Redis Pub/Sub event bus publishing stage changes to `tryon:job:{job_id}:events`."""

    def __init__(self, redis_url: str, *, history_ttl_seconds: int = 900) -> None:
        self._redis = Redis.from_url(redis_url, decode_responses=True)
        self._history_ttl = history_ttl_seconds

    @staticmethod
    def channel_name(job_id: str) -> str:
        return f"tryon:job:{job_id}:events"

    @staticmethod
    def history_key(job_id: str) -> str:
        return f"tryon:job:{job_id}:history"

    async def publish(self, event: TryOnProgressEvent) -> None:
        serialized = event.to_json()
        hkey = self.history_key(event.job_id)
        channel = self.channel_name(event.job_id)
        try:
            pipe = self._redis.pipeline()
            pipe.rpush(hkey, serialized)
            pipe.expire(hkey, self._history_ttl)
            pipe.publish(channel, serialized)
            await pipe.execute()
        except RedisError:
            return

    @asynccontextmanager
    async def subscribe(self, job_id: uuid.UUID) -> AsyncIterator[EventSubscription]:
        job_str = str(job_id)
        pubsub = self._redis.pubsub()
        await pubsub.subscribe(self.channel_name(job_str))
        try:
            raw_history = await self._redis.lrange(self.history_key(job_str), 0, -1)
            replay = [TryOnProgressEvent.from_json(item) for item in (raw_history or [])]
            yield _RedisPubSubSubscription(replay, pubsub)
        finally:
            await pubsub.unsubscribe(self.channel_name(job_str))
            await pubsub.aclose()


_memory_event_bus = InMemoryTryOnEventBus()
_redis_event_bus: RedisPubSubTryOnEventBus | None = None


def get_tryon_event_bus() -> TryOnEventBus:
    global _redis_event_bus
    if (
        settings.tryon_queue_backend == "inprocess"
        or settings.redis_url.startswith("memory://")
        or settings.app_env == "test"
    ):
        return _memory_event_bus
    if _redis_event_bus is None:
        _redis_event_bus = RedisPubSubTryOnEventBus(settings.redis_url)
    return _redis_event_bus
