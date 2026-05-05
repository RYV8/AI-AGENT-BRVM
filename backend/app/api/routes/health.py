from __future__ import annotations

import httpx
import redis.asyncio as redis_asyncio
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.core.config import LOCAL_ENVIRONMENTS, Settings, get_settings
from app.db.session import get_engine
from app.llm.registry import build_default_registry

router = APIRouter()


async def _probe_database(settings: Settings) -> dict[str, object]:
    try:
        engine = get_engine(settings)
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        return {"ok": True}
    except Exception as exc:  # pragma: no cover - depends on runtime services
        return {"ok": False, "detail": f"{exc.__class__.__name__}: {exc}"}


async def _probe_redis(settings: Settings) -> dict[str, object]:
    client = redis_asyncio.from_url(settings.redis_url, encoding="utf-8", decode_responses=True)
    try:
        await client.ping()
        return {"ok": True}
    except Exception as exc:  # pragma: no cover - depends on runtime services
        return {"ok": False, "detail": f"{exc.__class__.__name__}: {exc}"}
    finally:
        await client.aclose()


async def _probe_supabase_auth(settings: Settings) -> dict[str, object]:
    if not settings.supabase_url or not settings.supabase_anon_key_value:
        if settings.app_env in LOCAL_ENVIRONMENTS:
            return {
                "ok": True,
                "skipped": True,
                "detail": "Supabase auth is not configured in local or test environments.",
            }
        return {"ok": False, "detail": "Supabase auth is not configured."}

    url = f"{settings.supabase_url}/auth/v1/settings"
    headers = {
        "apikey": settings.supabase_anon_key_value,
        "Authorization": f"Bearer {settings.supabase_anon_key_value}",
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, headers=headers)
        if response.status_code >= 400:
            return {"ok": False, "detail": f"HTTP {response.status_code}"}
        return {"ok": True}
    except httpx.HTTPError as exc:  # pragma: no cover - depends on runtime services
        return {"ok": False, "detail": f"{exc.__class__.__name__}: {exc}"}


async def _probe_whatsapp_provider(settings: Settings) -> dict[str, object]:
    provider = settings.whatsapp_provider
    if provider == "console":
        return {"ok": True, "provider": provider}
    if provider == "twilio":
        missing: list[str] = []
        if not settings.whatsapp_twilio_account_sid:
            missing.append("WHATSAPP_TWILIO_ACCOUNT_SID")
        if not settings.whatsapp_twilio_auth_token_value:
            missing.append("WHATSAPP_TWILIO_AUTH_TOKEN")
        if not settings.whatsapp_twilio_from_number:
            missing.append("WHATSAPP_TWILIO_FROM_NUMBER")
        if missing:
            return {
                "ok": False,
                "provider": provider,
                "detail": "Missing WhatsApp provider settings: " + ", ".join(missing),
            }
        return {"ok": True, "provider": provider}
    return {"ok": False, "provider": provider, "detail": "Unsupported WhatsApp provider."}


async def _build_readiness_payload() -> tuple[dict[str, object], int]:
    settings = get_settings()
    registry = build_default_registry(settings)

    database = await _probe_database(settings)
    redis = await _probe_redis(settings)
    supabase_auth = await _probe_supabase_auth(settings)
    whatsapp = await _probe_whatsapp_provider(settings)
    checks = {
        "database": database,
        "redis": redis,
        "supabase_auth": supabase_auth,
        "whatsapp": whatsapp,
    }
    all_ready = all(bool(item.get("ok")) for item in checks.values())
    payload = {
        "status": "ready" if all_ready else "not_ready",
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
        "checks": checks,
    }
    return payload, 200 if all_ready else 503


@router.get("/live", tags=["health"])
async def live() -> dict[str, str]:
    settings = get_settings()
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
    }


@router.get("/ready", tags=["health"])
async def ready() -> JSONResponse:
    payload, status_code = await _build_readiness_payload()
    return JSONResponse(status_code=status_code, content=payload)


@router.get("/health", tags=["health"], deprecated=True)
async def health() -> JSONResponse:
    payload, status_code = await _build_readiness_payload()
    return JSONResponse(status_code=status_code, content=payload)
