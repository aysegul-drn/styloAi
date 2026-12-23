import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.fit import router as fit_router
from app.api.health import router as health_router
from app.api.outfits import router as outfits_router
from app.api.products import router as products_router
from app.api.tryon import router as tryon_router
from app.api.users import router as users_router
from app.api.wardrobe import router as wardrobe_router
from app.core.config import settings
from app.core.errors import register_exception_handlers
from app.core.request_id import RequestIdMiddleware
from app.core.security import SecurityHeadersMiddleware
from app.services.retention import retention_scheduler_loop


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    stop_event = asyncio.Event()
    task: asyncio.Task[None] | None = None
    if settings.enable_retention_scheduler:
        task = asyncio.create_task(retention_scheduler_loop(stop_event))
    try:
        yield
    finally:
        if task is not None:
            stop_event.set()
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task


def create_app() -> FastAPI:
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
    application.add_middleware(SecurityHeadersMiddleware)
    application.add_middleware(RequestIdMiddleware)
    register_exception_handlers(application)
    application.include_router(health_router)
    application.include_router(auth_router)
    application.include_router(users_router)
    application.include_router(products_router)
    application.include_router(fit_router)
    application.include_router(outfits_router)
    application.include_router(tryon_router)
    application.include_router(wardrobe_router)
    return application


app = create_app()
