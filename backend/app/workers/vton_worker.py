"""ARQ worker entrypoint dedicated to the `vton` queue."""

import uuid
from typing import Any

from arq.connections import RedisSettings

from app.core.config import settings
from app.services.tryon.worker import VTON_QUEUE_NAME, execute_tryon_job


async def run_vton_job(
    _ctx: dict[str, Any],
    job_id_str: str,
    garment_object_key: str | None = None,
) -> None:
    await execute_tryon_job(
        uuid.UUID(job_id_str),
        garment_object_key=garment_object_key,
    )


class WorkerSettings:
    functions = [run_vton_job]
    queue_name = settings.tryon_queue_name or VTON_QUEUE_NAME
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
    job_timeout = int(settings.tryon_job_hard_timeout_seconds) + 10
    max_tries = 1
    allow_abort_jobs = True
