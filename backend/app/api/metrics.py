"""F11-7: Zero-PII AI and VTON cost telemetry summary endpoint."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.models.auth import User
from app.services.cost_telemetry import get_cost_telemetry_service

router = APIRouter(prefix="/api/v1/metrics", tags=["metrics"])


@router.get("/ai-cost")
async def get_ai_cost_metrics(
    _: Annotated[User, Depends(get_current_user)],
) -> dict[str, Any]:
    return await get_cost_telemetry_service().get_summary()
