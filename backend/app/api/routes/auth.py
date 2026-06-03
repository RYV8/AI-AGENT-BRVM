from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth_schemas import (
    AuthLoginRequest,
    AuthPasswordResetRequest,
    AuthSessionResponse,
    AuthSignupRequest,
    AuthUserResponse,
    UserPreferenceResponse,
    UserPreferenceUpdateRequest,
)
from app.api.rate_limit import enforce_rate_limit
from app.api.schemas import APIMessage
from app.auth.deps import require_authenticated_user
from app.auth.service import AuthService, AuthServiceError, AuthenticatedUser, get_auth_service
from app.db.session import get_db_session

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def _to_http_exception(exc: AuthServiceError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail={"error": exc.error, "message": exc.detail})


def _serialize_preferences(auth: AuthenticatedUser) -> UserPreferenceResponse:
    preferences = auth.preferences
    return UserPreferenceResponse(
        risk_profile=preferences.risk_profile,
        whatsapp_number=preferences.whatsapp_number,
        whatsapp_confirmed=preferences.whatsapp_confirmed,
        auto_send=preferences.auto_send,
        audio_duration=preferences.audio_duration,
        video_duration=preferences.video_duration,
        level=preferences.level,
        style=preferences.style,
    )


def _serialize_session(auth: AuthenticatedUser | None, *, authenticated: bool, message: str | None = None) -> AuthSessionResponse:
    if auth is None:
        return AuthSessionResponse(authenticated=False, message=message)
    return AuthSessionResponse(
        authenticated=authenticated,
        message=message,
        user=AuthUserResponse(
            id=auth.profile.id,
            email=auth.profile.email,
            full_name=auth.profile.full_name,
            avatar_url=auth.profile.avatar_url,
            roles=auth.roles,
            plan_code=auth.plan_code,
            email_verified=auth.profile.email_verified_at is not None,
        ),
        preferences=_serialize_preferences(auth),
    )


@router.post("/signup", response_model=AuthSessionResponse, status_code=status.HTTP_201_CREATED)
async def sign_up(
    request: Request,
    response: Response,
    payload: AuthSignupRequest,
    db: AsyncSession = Depends(get_db_session),
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthSessionResponse:
    enforce_rate_limit(request, scope="auth_signup", limit=20, window_seconds=60)
    try:
        issued = await auth_service.sign_up(
            db,
            request=request,
            email=payload.email,
            password=payload.password,
            full_name=payload.full_name,
        )
    except AuthServiceError as exc:
        raise _to_http_exception(exc) from exc

    if issued.token:
        auth_service.apply_session_cookie(response, issued.token)
    return _serialize_session(issued.auth, authenticated=issued.token is not None, message=issued.message)


@router.post("/login", response_model=AuthSessionResponse)
async def login(
    request: Request,
    response: Response,
    payload: AuthLoginRequest,
    db: AsyncSession = Depends(get_db_session),
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthSessionResponse:
    enforce_rate_limit(request, scope="auth_login", limit=30, window_seconds=60)
    try:
        issued = await auth_service.login(
            db,
            request=request,
            email=payload.email,
            password=payload.password,
        )
    except AuthServiceError as exc:
        raise _to_http_exception(exc) from exc

    if issued.token is None:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail={"error": "session_issue_failed"})
    auth_service.apply_session_cookie(response, issued.token)
    return _serialize_session(issued.auth, authenticated=True, message=issued.message)


@router.post("/logout", response_model=AuthSessionResponse)
async def logout(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db_session),
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthSessionResponse:
    enforce_rate_limit(request, scope="auth_logout", limit=60, window_seconds=60)
    await auth_service.logout(db, request=request)
    auth_service.clear_session_cookie(response)
    return AuthSessionResponse(authenticated=False, message="logout_completed")


@router.post("/password/reset", response_model=APIMessage)
async def password_reset(
    request: Request,
    payload: AuthPasswordResetRequest,
    db: AsyncSession = Depends(get_db_session),
    auth_service: AuthService = Depends(get_auth_service),
) -> APIMessage:
    enforce_rate_limit(request, scope="auth_password_reset", limit=20, window_seconds=60)
    try:
        await auth_service.request_password_reset(db, request=request, email=payload.email)
    except AuthServiceError as exc:
        raise _to_http_exception(exc) from exc
    return APIMessage(message="password_reset_requested", detail="Si le compte existe, un e-mail de reinitialisation a ete envoye.")


@router.get("/session", response_model=AuthSessionResponse)
async def get_session(
    request: Request,
    db: AsyncSession = Depends(get_db_session),
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthSessionResponse:
    enforce_rate_limit(request, scope="auth_session", limit=240, window_seconds=60)
    auth = await auth_service.get_authenticated_user(db, request=request)
    return _serialize_session(auth, authenticated=auth is not None)


@router.get("/preferences", response_model=UserPreferenceResponse)
async def get_preferences(
    request: Request,
    auth: AuthenticatedUser = Depends(require_authenticated_user),
) -> UserPreferenceResponse:
    enforce_rate_limit(request, scope="auth_preferences", limit=180, window_seconds=60)
    return _serialize_preferences(auth)


@router.put("/preferences", response_model=UserPreferenceResponse)
async def update_preferences(
    request: Request,
    payload: UserPreferenceUpdateRequest,
    db: AsyncSession = Depends(get_db_session),
    auth_service: AuthService = Depends(get_auth_service),
    auth: AuthenticatedUser = Depends(require_authenticated_user),
) -> UserPreferenceResponse:
    enforce_rate_limit(request, scope="auth_preferences_update", limit=120, window_seconds=60)
    updated = await auth_service.update_preferences(db, auth=auth, payload=payload.model_dump(exclude_unset=True))
    return _serialize_preferences(updated)
