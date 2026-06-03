from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.rate_limit import enforce_rate_limit
from app.api.schemas import APIMessage
from app.api.whatsapp_schemas import (
    WhatsAppOverviewResponse,
    WhatsAppSendPackRequest,
    WhatsAppSendPackResponse,
    WhatsAppVerificationConfirmRequest,
    WhatsAppVerificationConfirmResponse,
    WhatsAppVerificationStartRequest,
    WhatsAppVerificationStartResponse,
)
from app.auth.deps import require_endpoint_access
from app.auth.service import AuthenticatedUser
from app.db.session import get_db_session
from app.whatsapp.service import WhatsAppService, WhatsAppServiceError, get_whatsapp_service

router = APIRouter(prefix="/api/v1/whatsapp", tags=["whatsapp"])


def _to_http_exception(exc: WhatsAppServiceError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail={"error": exc.error, "message": exc.detail})


@router.get("/me", response_model=WhatsAppOverviewResponse)
async def get_whatsapp_overview(
    request: Request,
    auth: AuthenticatedUser = Depends(require_endpoint_access("whatsapp.overview")),
    db: AsyncSession = Depends(get_db_session),
    whatsapp_service: WhatsAppService = Depends(get_whatsapp_service),
) -> WhatsAppOverviewResponse:
    enforce_rate_limit(request, scope="whatsapp_overview", limit=180, window_seconds=60)
    return await whatsapp_service.get_overview(db, profile_id=auth.profile.id, plan_code=auth.plan_code)


@router.post("/verification/start", response_model=WhatsAppVerificationStartResponse)
async def start_whatsapp_verification(
    request: Request,
    payload: WhatsAppVerificationStartRequest,
    auth: AuthenticatedUser = Depends(require_endpoint_access("whatsapp.verification_start")),
    db: AsyncSession = Depends(get_db_session),
    whatsapp_service: WhatsAppService = Depends(get_whatsapp_service),
) -> WhatsAppVerificationStartResponse:
    enforce_rate_limit(request, scope="whatsapp_verification_start", limit=20, window_seconds=60)
    try:
        return await whatsapp_service.start_verification(
            db,
            profile_id=auth.profile.id,
            plan_code=auth.plan_code,
            phone_number=payload.phone_number,
            consent=payload.consent,
        )
    except WhatsAppServiceError as exc:
        raise _to_http_exception(exc) from exc


@router.post("/verification/confirm", response_model=WhatsAppVerificationConfirmResponse)
async def confirm_whatsapp_verification(
    request: Request,
    payload: WhatsAppVerificationConfirmRequest,
    auth: AuthenticatedUser = Depends(require_endpoint_access("whatsapp.verification_confirm")),
    db: AsyncSession = Depends(get_db_session),
    whatsapp_service: WhatsAppService = Depends(get_whatsapp_service),
) -> WhatsAppVerificationConfirmResponse:
    enforce_rate_limit(request, scope="whatsapp_verification_confirm", limit=40, window_seconds=60)
    try:
        return await whatsapp_service.confirm_verification(
            db,
            profile_id=auth.profile.id,
            plan_code=auth.plan_code,
            challenge_id=payload.challenge_id,
            code=payload.code,
        )
    except WhatsAppServiceError as exc:
        raise _to_http_exception(exc) from exc


@router.delete("/link", response_model=APIMessage)
async def unlink_whatsapp_account(
    request: Request,
    auth: AuthenticatedUser = Depends(require_endpoint_access("whatsapp.unlink")),
    db: AsyncSession = Depends(get_db_session),
    whatsapp_service: WhatsAppService = Depends(get_whatsapp_service),
) -> APIMessage:
    enforce_rate_limit(request, scope="whatsapp_unlink", limit=60, window_seconds=60)
    try:
        return await whatsapp_service.unlink_account(
            db,
            profile_id=auth.profile.id,
            plan_code=auth.plan_code,
        )
    except WhatsAppServiceError as exc:
        raise _to_http_exception(exc) from exc


@router.post("/send-pack", response_model=WhatsAppSendPackResponse)
async def send_whatsapp_pack(
    request: Request,
    payload: WhatsAppSendPackRequest,
    auth: AuthenticatedUser = Depends(require_endpoint_access("whatsapp.send_pack")),
    db: AsyncSession = Depends(get_db_session),
    whatsapp_service: WhatsAppService = Depends(get_whatsapp_service),
) -> WhatsAppSendPackResponse:
    enforce_rate_limit(request, scope="whatsapp_send_pack", limit=60, window_seconds=60)
    try:
        return await whatsapp_service.send_analysis_pack(
            db,
            profile_id=auth.profile.id,
            plan_code=auth.plan_code,
            analysis_id=payload.analysis_id,
            asset_types=list(payload.asset_types),
            trigger_source=payload.trigger,
        )
    except WhatsAppServiceError as exc:
        raise _to_http_exception(exc) from exc
