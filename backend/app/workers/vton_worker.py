"""ARQ worker entrypoint dedicated to the `vton` queue with heartbeat & zombie reaper."""

import uuid
from typing import Any

from arq import cron
from arq.connections import RedisSettings

from app.core.config import settings
from app.services.tryon.reaper import reap_zombie_tryon_jobs, record_worker_heartbeat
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


async def cron_reap_zombie_jobs(_ctx: dict[str, Any]) -> None:
    await record_worker_heartbeat()
    await reap_zombie_tryon_jobs()


async def cron_worker_heartbeat(_ctx: dict[str, Any]) -> None:
    await record_worker_heartbeat()


class WorkerSettings:
    functions = [run_vton_job]
    cron_jobs = [
        cron(cron_worker_heartbeat, second={0, 30}),
        cron(cron_reap_zombie_jobs, second={15, 45}),
    ]
    queue_name = settings.tryon_queue_name or VTON_QUEUE_NAME
    redis_settings = RedisSettings.from_dsn(settings.redis_url)
    # Visibility / hard timeout + late-ack semantics: job remains in ARQ in-progress set
    # until completion or `job_timeout`, after which the reaper refunds quota & logs to DLQ.
    job_timeout = int(settings.tryon_job_hard_timeout_seconds) + 10
    max_tries = 1
    max_jobs = 10
    keep_result = 300
    health_check_interval = 30
    allow_abort_jobs = True
