import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.compliance import router as compliance_router
from app.api.fit import router as fit_router
from app.api.health import router as health_router
from app.api.metrics import router as metrics_router
from app.api.outfits import router as outfits_router
from app.api.products import router as products_router
from app.api.tryon import router as tryon_router
from app.api.users import router as users_router
from app.api.wardrobe import router as wardrobe_router
from app.core.config import settings
from app.core.errors import register_exception_handlers
from app.core.http_client import close_http_client
from app.core.redis_pool import close_redis_pool
from app.core.request_id import RequestIdMiddleware
from app.core.security import JsonBodySizeLimitMiddleware, SecurityHeadersMiddleware
from app.core.telemetry import install_zero_pii_logging
from app.services.retention import retention_scheduler_loop
from app.services.tryon.reaper import zombie_reaper_loop


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    stop_event = asyncio.Event()
    tasks: list[asyncio.Task[None]] = []
    if settings.enable_retention_scheduler:
        tasks.append(asyncio.create_task(retention_scheduler_loop(stop_event)))
    if settings.enable_tryon_reaper:
        tasks.append(asyncio.create_task(zombie_reaper_loop(stop_event)))
    try:
        yield
    finally:
        stop_event.set()
        for task in tasks:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        await close_http_client()
        await close_redis_pool()


def create_app() -> FastAPI:
    install_zero_pii_logging()
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-Request-ID"],
    )
    application.add_middleware(JsonBodySizeLimitMiddleware)
    application.add_middleware(SecurityHeadersMiddleware)
    application.add_middleware(RequestIdMiddleware)
    register_exception_handlers(application)
    application.include_router(health_router)
    application.include_router(metrics_router)
    application.include_router(compliance_router)
    application.include_router(auth_router)
    application.include_router(users_router)
    application.include_router(products_router)
    application.include_router(fit_router)
    application.include_router(outfits_router)
    application.include_router(tryon_router)
    application.include_router(wardrobe_router)
    return application


app = create_app()
