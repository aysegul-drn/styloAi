from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.redis_pool import get_redis_client, is_redis_configured
from app.db.session import get_db_session
from app.services.storage import ObjectStorage, get_object_storage
from app.services.tryon.reaper import is_worker_healthy

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str


class ReadinessResponse(BaseModel):
    status: str
    service: str
    version: str
    checks: dict[str, str]


@router.get("/health", response_model=HealthResponse)
async def get_health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        service="styloai-api",
        version=settings.app_version,
    )


@router.get("/health/live", response_model=HealthResponse)
async def get_liveness() -> HealthResponse:
    return HealthResponse(
        status="ok",
        service="styloai-api",
        version=settings.app_version,
    )


@router.get(
    "/health/ready",
    response_model=ReadinessResponse,
    responses={503: {"model": ReadinessResponse}},
)
async def get_readiness(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    storage: Annotated[ObjectStorage, Depends(get_object_storage)],
) -> ReadinessResponse | JSONResponse:
    checks: dict[str, str] = {}
    all_ok = True

    # 1. PostgreSQL / DB check
    try:
        await session.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception:
        checks["database"] = "error"
        all_ok = False

    # 2. Redis check
    if not is_redis_configured():
        checks["redis"] = "ok (inmemory)"
    else:
        try:
            pong = await get_redis_client().ping()
            checks["redis"] = "ok" if pong else "error"
            if not pong:
                all_ok = False
        except RedisError:
            checks["redis"] = "error"
            all_ok = False

    # 3. Object storage (R2/S3/MinIO) check
    try:
        storage_ok = await storage.check_health()
        checks["storage"] = "ok" if storage_ok else "error"
        if not storage_ok:
            all_ok = False
    except Exception:
        checks["storage"] = "error"
        all_ok = False

    # 4. VTON worker heartbeat check
    worker_ok, worker_status = await is_worker_healthy()
    checks["worker"] = worker_status
    if not worker_ok:
        all_ok = False

    payload = ReadinessResponse(
        status="ready" if all_ok else "not_ready",
        service="styloai-api",
        version=settings.app_version,
        checks=checks,
    )
    if not all_ok:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload.model_dump(),
        )
    return payload
