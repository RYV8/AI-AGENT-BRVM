from __future__ import annotations

from fastapi import APIRouter

from app.core.config import get_settings
from app.llm.registry import build_default_registry

router = APIRouter()


@router.get("/health", tags=["health"])
async def health() -> dict[str, object]:
    settings = get_settings()
    registry = build_default_registry(settings)
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
        "providers": settings.provider_state(),
        "llm_profiles": registry.profile_names,
        "market": {
            "timezone": settings.default_market_timezone,
            "session_open": settings.brvm_session_open,
            "session_close": settings.brvm_session_close,
            "schedule_path": settings.market_schedule_path,
        },
    }
