from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import get_settings
from app.core.exceptions import BRVMInfrastructureError
from app.core.logging import configure_logging, get_logger

logger = get_logger(__name__)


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
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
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
