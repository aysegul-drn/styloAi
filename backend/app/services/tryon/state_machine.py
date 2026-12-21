"""F6-3: Deterministic VTON job state machine and atomic DB transition helper.

Valid transitions:
queued -> preprocessing -> parsing_garment -> fitting -> postprocessing -> done | failed | cancelled
(and any non-terminal state -> failed | cancelled).
Terminal states (done, failed, cancelled) allow zero outgoing transitions.
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.models.tryon import TryOnJob
from app.schemas.tryon import TryOnJobState

TERMINAL_TRYON_STATES: frozenset[TryOnJobState] = frozenset({"done", "failed", "cancelled"})

ALLOWED_TRANSITIONS: dict[TryOnJobState, frozenset[TryOnJobState]] = {
    "queued": frozenset({"preprocessing", "failed", "cancelled"}),
    "preprocessing": frozenset({"parsing_garment", "failed", "cancelled"}),
    "parsing_garment": frozenset({"fitting", "failed", "cancelled"}),
    "fitting": frozenset({"postprocessing", "failed", "cancelled"}),
    "postprocessing": frozenset({"done", "failed", "cancelled"}),
    "done": frozenset(),
    "failed": frozenset(),
    "cancelled": frozenset(),
}

_ALLOWED_SOURCES_BY_TARGET: dict[TryOnJobState, tuple[TryOnJobState, ...]] = {
    target: tuple(src for src, targets in ALLOWED_TRANSITIONS.items() if target in targets)
    for target in ALLOWED_TRANSITIONS
}


class InvalidTryOnTransitionError(AppError):
    def __init__(self, current_status: str, target_status: str) -> None:
        super().__init__(
            code="INVALID_JOB_STATE_TRANSITION",
            message=(
                f"Sanal giydirme işi '{current_status}' durumundan "
                f"'{target_status}' durumuna geçirilemez."
            ),
            status_code=409,
        )
        self.current_status = current_status
        self.target_status = target_status


def is_valid_transition(current: TryOnJobState, target: TryOnJobState) -> bool:
    return target in ALLOWED_TRANSITIONS.get(current, frozenset())


def is_terminal_state(state: str) -> bool:
    return state in TERMINAL_TRYON_STATES


async def transition_tryon_job_state(
    session: AsyncSession,
    *,
    job_id: uuid.UUID,
    target_status: TryOnJobState,
    provider_job_id: str | None = None,
    result_object_key: str | None = None,
    error_code: str | None = None,
    cost_units: int | None = None,
    duration_ms: int | None = None,
) -> TryOnJob:
    """Atomically transition a TryOnJob in the DB if and only if the transition is legal."""
    allowed_sources = _ALLOWED_SOURCES_BY_TARGET.get(target_status, ())
    if not allowed_sources:
        current = (
            await session.execute(select(TryOnJob.status).where(TryOnJob.id == job_id))
        ).scalar_one_or_none()
        if current is None:
            raise AppError(
                code="TRYON_JOB_NOT_FOUND",
                message="Sanal giydirme işi bulunamadı.",
                status_code=404,
            )
        raise InvalidTryOnTransitionError(str(current), target_status)

    now = datetime.now(UTC)
    values: dict[str, Any] = {
        "status": target_status,
        "stage": target_status,
        "updated_at": now,
    }
    if target_status in TERMINAL_TRYON_STATES:
        values["completed_at"] = now
    if provider_job_id is not None:
        values["provider_job_id"] = provider_job_id
    if result_object_key is not None:
        values["result_object_key"] = result_object_key
    if error_code is not None:
        values["error_code"] = error_code
    if cost_units is not None:
        values["cost_units"] = cost_units
    if duration_ms is not None:
        values["duration_ms"] = duration_ms

    stmt = (
        update(TryOnJob)
        .where(
            TryOnJob.id == job_id,
            TryOnJob.status.in_(allowed_sources),
        )
        .values(**values)
    )
    result = await session.execute(stmt)
    if (result.rowcount or 0) == 0:
        await session.rollback()
        existing = (
            await session.execute(select(TryOnJob).where(TryOnJob.id == job_id))
        ).scalar_one_or_none()
        if existing is None:
            raise AppError(
                code="TRYON_JOB_NOT_FOUND",
                message="Sanal giydirme işi bulunamadı.",
                status_code=404,
            )
        raise InvalidTryOnTransitionError(existing.status, target_status)

    await session.commit()
    refreshed = (
        await session.execute(select(TryOnJob).where(TryOnJob.id == job_id))
    ).scalar_one()
    await session.refresh(refreshed)
    return refreshed
