from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import get_settings
from app.core.exceptions import BRVMInfrastructureError
from app.core.logging import configure_logging, get_logger

logger = get_logger(__name__)


def _normalize_request_origin(raw_value: str | None) -> str | None:
    if raw_value is None:
        return None

    candidate = raw_value.strip()
    if not candidate:
        return None

    parsed = urlsplit(candidate)
    if not parsed.scheme or not parsed.netloc:
        return None
    return urlunsplit((parsed.scheme, parsed.netloc, "", "", ""))


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        Path(settings.raw_storage_path).mkdir(parents=True, exist_ok=True)
        logger.info(
            "startup_completed",
            app_name=settings.app_name,
            environment=settings.app_env,
            market_timezone=settings.default_market_timezone,
        )
        yield

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Infrastructure backend for BRVM Analyst AI",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def enforce_browser_origin_protection(request: Request, call_next):
        if request.method.upper() in {"GET", "HEAD", "OPTIONS"}:
            return await call_next(request)
        if not request.url.path.startswith("/api/"):
            return await call_next(request)
        if request.cookies.get(settings.app_session_cookie_name) is None:
            return await call_next(request)

        sec_fetch_site = (request.headers.get("sec-fetch-site") or "").strip().lower()
        if sec_fetch_site == "cross-site":
            logger.warning("browser_origin_rejected", path=str(request.url.path), reason="sec_fetch_site_cross_site")
            return JSONResponse(
                status_code=403,
                content={
                    "detail": {
                        "error": "origin_forbidden",
                        "message": "La requete a ete bloquee pour des raisons de securite.",
                    }
                },
            )

        trusted_origins = set(settings.auth_trusted_origins)
        if trusted_origins:
            request_origin = _normalize_request_origin(request.headers.get("origin"))
            if request_origin is None:
                request_origin = _normalize_request_origin(request.headers.get("referer"))
            if request_origin is not None and request_origin not in trusted_origins:
                logger.warning(
                    "browser_origin_rejected",
                    path=str(request.url.path),
                    reason="origin_not_trusted",
                    origin=request_origin,
                )
                return JSONResponse(
                    status_code=403,
                    content={
                        "detail": {
                            "error": "origin_forbidden",
                            "message": "La requete a ete bloquee pour des raisons de securite.",
                        }
                    },
                )

        return await call_next(request)

    app.include_router(api_router)

    @app.exception_handler(BRVMInfrastructureError)
    async def handle_infrastructure_error(
        request: Request,
        exc: BRVMInfrastructureError,
    ) -> JSONResponse:
        logger.warning(
            "infrastructure_error",
            path=str(request.url.path),
            error_type=exc.__class__.__name__,
            detail=str(exc),
        )
        return JSONResponse(
            status_code=500,
            content={
                "detail": str(exc),
                "error_type": exc.__class__.__name__,
            },
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "unhandled_exception",
            path=str(request.url.path),
            error_type=exc.__class__.__name__,
        )
        return JSONResponse(
            status_code=500,
            content={"detail": "internal_server_error"},
        )

    return app


app = create_app()
