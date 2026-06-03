from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from fastapi import Request, Response
from sqlalchemy import  select
from sqlalchemy.ext.asyncio import AsyncSession

from app.billing.service import resolve_effective_subscription
from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.db.models import AppSession, AuthAuditEvent, PlanSubscription, UserPreference, UserProfile, UserRole
from app.whatsapp.service import apply_effective_whatsapp_preferences


logger = get_logger(__name__)


class AuthServiceError(Exception):
    def __init__(self, status_code: int, error: str, detail: str | None = None):
        super().__init__(detail or error)
        self.status_code = status_code
        self.error = error
        self.detail = detail or error


@dataclass(slots=True)
class SupabaseUserIdentity:
    id: str
    email: str
    full_name: str | None
    avatar_url: str | None
    email_verified_at: datetime | None


@dataclass(slots=True)
class AuthenticatedUser:
    profile: UserProfile
    roles: list[str]
    plan_code: str
    preferences: UserPreference
    session: AppSession | None = None


@dataclass(slots=True)
class IssuedSession:
    token: str | None
    auth: AuthenticatedUser
    message: str | None = None


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_datetime(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    normalized = value.strip().replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(normalized)
    except ValueError:
        return None


def _extract_supabase_error(payload: Any) -> str:
    if isinstance(payload, dict):
        for key in ("msg", "message", "error_description", "error"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return "auth_request_failed"


def _client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",", 1)[0].strip() or None
    if request.client is None:
        return None
    return request.client.host


def _hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class SupabaseAuthClient:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    def _headers(self) -> dict[str, str]:
        if not self.settings.supabase_url or not self.settings.supabase_anon_key_value:
            raise AuthServiceError(503, "auth_unavailable", "Supabase auth is not configured.")
        return {
            "apikey": self.settings.supabase_anon_key_value,
            "Authorization": f"Bearer {self.settings.supabase_anon_key_value}",
            "Content-Type": "application/json",
        }

    async def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        base_url = self.settings.supabase_url
        if not base_url:
            raise AuthServiceError(503, "auth_unavailable", "Supabase auth is not configured.")

        url = f"{base_url}/auth/v1{path}"
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, headers=self._headers(), json=payload)
        except httpx.HTTPError as exc:  # pragma: no cover - network/runtime failure
            raise AuthServiceError(503, "auth_upstream_unreachable", "Unable to reach the auth provider.") from exc

        content_type = response.headers.get("content-type", "")
        data: Any
        if "application/json" in content_type.lower():
            data = response.json()
        else:
            data = {"message": response.text}

        if response.status_code >= 400:
            status_code = 401 if response.status_code in {400, 401, 403, 422} else 503
            raise AuthServiceError(status_code, "auth_rejected", _extract_supabase_error(data))

        if not isinstance(data, dict):
            raise AuthServiceError(503, "auth_invalid_response", "Unexpected auth provider response.")
        return data

    @staticmethod
    def _parse_user(payload: dict[str, Any]) -> SupabaseUserIdentity:
        user_payload = payload.get("user") if isinstance(payload.get("user"), dict) else payload
        metadata = user_payload.get("user_metadata") if isinstance(user_payload.get("user_metadata"), dict) else {}
        raw_metadata = user_payload.get("raw_user_meta_data") if isinstance(user_payload.get("raw_user_meta_data"), dict) else {}
        full_name = metadata.get("full_name") or raw_metadata.get("full_name") or metadata.get("name") or raw_metadata.get("name")
        avatar_url = metadata.get("avatar_url") or raw_metadata.get("avatar_url")
        email = str(user_payload.get("email") or "").strip().lower()
        if not email:
            raise AuthServiceError(503, "auth_invalid_response", "Auth provider response does not contain an email.")
        user_id = str(user_payload.get("id") or "").strip()
        if not user_id:
            raise AuthServiceError(503, "auth_invalid_response", "Auth provider response does not contain a user id.")
        return SupabaseUserIdentity(
            id=user_id,
            email=email,
            full_name=str(full_name).strip() if isinstance(full_name, str) and full_name.strip() else None,
            avatar_url=str(avatar_url).strip() if isinstance(avatar_url, str) and avatar_url.strip() else None,
            email_verified_at=_parse_datetime(
                user_payload.get("email_confirmed_at") or user_payload.get("confirmed_at") or user_payload.get("confirmed_at")
            ),
        )

    async def sign_up(self, *, email: str, password: str, full_name: str) -> tuple[SupabaseUserIdentity, bool]:
        payload = await self._post(
            "/signup",
            {
                "email": email,
                "password": password,
                "data": {"full_name": full_name},
            },
        )
        user_payload = payload.get("user") if isinstance(payload.get("user"), dict) else payload.get("session")
        if user_payload is None and isinstance(payload.get("session"), dict):
            user_payload = payload["session"].get("user")
        if user_payload is None:
            user_payload = payload
        has_session = bool(payload.get("access_token") or payload.get("session"))
        return self._parse_user(user_payload if isinstance(user_payload, dict) else payload), has_session

    async def sign_in_password(self, *, email: str, password: str) -> SupabaseUserIdentity:
        payload = await self._post(
            "/token?grant_type=password",
            {
                "email": email,
                "password": password,
            },
        )
        return self._parse_user(payload)

    async def request_password_reset(self, *, email: str, redirect_to: str | None) -> None:
        payload: dict[str, Any] = {"email": email}
        if redirect_to:
            payload["redirect_to"] = redirect_to
        await self._post("/recover", payload)


class AuthService:
    def __init__(self, settings: Settings | None = None, supabase_client: SupabaseAuthClient | None = None):
        self.settings = settings or get_settings()
        self.supabase_client = supabase_client or SupabaseAuthClient(self.settings)

    def apply_session_cookie(self, response: Response, token: str) -> None:
        response.set_cookie(
            key=self.settings.app_session_cookie_name,
            value=token,
            httponly=True,
            secure=self.settings.app_session_cookie_secure,
            samesite=self.settings.app_session_cookie_samesite,
            domain=self.settings.app_session_cookie_domain,
            max_age=self.settings.app_session_ttl_hours * 60 * 60,
            path="/",
        )

    def clear_session_cookie(self, response: Response) -> None:
        response.delete_cookie(
            key=self.settings.app_session_cookie_name,
            httponly=True,
            secure=self.settings.app_session_cookie_secure,
            samesite=self.settings.app_session_cookie_samesite,
            domain=self.settings.app_session_cookie_domain,
            path="/",
        )

    async def _record_audit_event(
        self,
        db: AsyncSession,
        *,
        event_type: str,
        request: Request | None = None,
        user_profile_id: str | None = None,
        event_status: str = "success",
        detail: str | None = None,
        metadata_json: dict[str, Any] | None = None,
    ) -> None:
        db.add(
            AuthAuditEvent(
                user_profile_id=user_profile_id,
                event_type=event_type,
                event_status=event_status,
                ip_address=_client_ip(request) if request else None,
                user_agent=request.headers.get("user-agent") if request else None,
                detail=detail,
                metadata_json=metadata_json,
            )
        )

    async def _get_or_create_profile(self, db: AsyncSession, identity: SupabaseUserIdentity) -> UserProfile:
        profile = await db.scalar(select(UserProfile).where(UserProfile.supabase_user_id == identity.id))
        if profile is None:
            profile = await db.scalar(select(UserProfile).where(UserProfile.email == identity.email))

        if profile is None:
            profile = UserProfile(
                supabase_user_id=identity.id,
                email=identity.email,
                full_name=identity.full_name,
                avatar_url=identity.avatar_url,
                email_verified_at=identity.email_verified_at,
                is_active=True,
            )
            db.add(profile)
            await db.flush()
            return profile

        profile.supabase_user_id = identity.id
        profile.email = identity.email
        if identity.full_name:
            profile.full_name = identity.full_name
        if identity.avatar_url:
            profile.avatar_url = identity.avatar_url
        if identity.email_verified_at is not None:
            profile.email_verified_at = identity.email_verified_at
        return profile

    async def _ensure_standard_role(self, db: AsyncSession, profile: UserProfile) -> None:
        existing_roles = (
            await db.scalars(select(UserRole).where(UserRole.user_profile_id == profile.id))
        ).all()
        if any(role.role == "standard" for role in existing_roles):
            return
        db.add(UserRole(user_profile_id=profile.id, role="standard", assigned_reason="default_access"))
        await db.flush()

    async def _get_active_plan(self, db: AsyncSession, profile: UserProfile) -> PlanSubscription:
        return await resolve_effective_subscription(db, profile_id=profile.id, settings=self.settings)

    async def _get_or_create_preferences(self, db: AsyncSession, profile: UserProfile) -> UserPreference:
        preferences = await db.scalar(select(UserPreference).where(UserPreference.user_profile_id == profile.id))
        if preferences is not None:
            return preferences

        preferences = UserPreference(user_profile_id=profile.id)
        db.add(preferences)
        await db.flush()
        return preferences

    async def _load_roles(self, db: AsyncSession, profile: UserProfile, plan_code: str) -> list[str]:
        role_rows = (await db.scalars(select(UserRole).where(UserRole.user_profile_id == profile.id))).all()
        roles = {row.role for row in role_rows}
        roles.add("standard")
        if profile.email.lower() in set(self.settings.auth_admin_emails):
            roles.add("admin")
        if plan_code.lower() == "pro":
            roles.add("pro")
        return sorted(roles)

    async def _build_authenticated_user(
        self,
        db: AsyncSession,
        *,
        profile: UserProfile,
        session_row: AppSession | None = None,
    ) -> AuthenticatedUser:
        plan = await self._get_active_plan(db, profile)
        preferences = await self._get_or_create_preferences(db, profile)
        preferences = await apply_effective_whatsapp_preferences(
            db,
            profile_id=profile.id,
            plan_code=plan.plan_code,
            settings=self.settings,
            preferences=preferences,
        )
        roles = await self._load_roles(db, profile, plan.plan_code)
        return AuthenticatedUser(
            profile=profile,
            roles=roles,
            plan_code=plan.plan_code,
            preferences=preferences,
            session=session_row,
        )

    async def _issue_session(self, db: AsyncSession, *, profile: UserProfile, request: Request) -> tuple[AppSession, str]:
        token = secrets.token_urlsafe(48)
        row = AppSession(
            user_profile_id=profile.id,
            session_token_hash=_hash_session_token(token),
            user_agent=request.headers.get("user-agent"),
            ip_address=_client_ip(request),
            expires_at=_utc_now() + timedelta(hours=self.settings.app_session_ttl_hours),
        )
        db.add(row)
        await db.flush()
        return row, token

    async def sign_up(
        self,
        db: AsyncSession,
        *,
        request: Request,
        email: str,
        password: str,
        full_name: str,
    ) -> IssuedSession:
        identity, has_session = await self.supabase_client.sign_up(email=email, password=password, full_name=full_name)
        profile = await self._get_or_create_profile(db, identity)
        await self._ensure_standard_role(db, profile)

        token: str | None = None
        session_row: AppSession | None = None
        message: str | None = None
        if has_session:
            profile.last_login_at = _utc_now()
            session_row, token = await self._issue_session(db, profile=profile, request=request)
            message = "signup_completed"
        else:
            message = "verification_email_sent"

        await self._record_audit_event(
            db,
            event_type="signup",
            request=request,
            user_profile_id=profile.id,
            metadata_json={"email": profile.email, "session_issued": has_session},
        )
        await db.commit()
        auth = await self._build_authenticated_user(db, profile=profile, session_row=session_row)
        logger.info(
            "auth_signup_completed",
            profile_id=profile.id,
            plan_code=auth.plan_code,
            session_issued=has_session,
        )
        return IssuedSession(token=token, auth=auth, message=message)

    async def login(
        self,
        db: AsyncSession,
        *,
        request: Request,
        email: str,
        password: str,
    ) -> IssuedSession:
        try:
            identity = await self.supabase_client.sign_in_password(email=email, password=password)
        except AuthServiceError:
            await self._record_audit_event(
                db,
                event_type="login",
                request=request,
                event_status="failed",
                detail="invalid_credentials",
                metadata_json={"email": email},
            )
            await db.commit()
            logger.warning("auth_login_failed", client_ip=_client_ip(request), email_domain=email.split("@", 1)[-1] if "@" in email else None)
            raise

        profile = await self._get_or_create_profile(db, identity)
        profile.last_login_at = _utc_now()
        await self._ensure_standard_role(db, profile)
        session_row, token = await self._issue_session(db, profile=profile, request=request)
        await self._record_audit_event(
            db,
            event_type="login",
            request=request,
            user_profile_id=profile.id,
            metadata_json={"email": profile.email},
        )
        await db.commit()
        auth = await self._build_authenticated_user(db, profile=profile, session_row=session_row)
        logger.info(
            "auth_login_completed",
            profile_id=profile.id,
            plan_code=auth.plan_code,
            session_id=session_row.id,
        )
        return IssuedSession(token=token, auth=auth, message="login_completed")

    async def logout(self, db: AsyncSession, *, request: Request) -> None:
        token = request.cookies.get(self.settings.app_session_cookie_name)
        if token:
            session_row = await db.scalar(
                select(AppSession).where(
                    AppSession.session_token_hash == _hash_session_token(token),
                    AppSession.revoked_at.is_(None),
                )
            )
            if session_row is not None:
                session_row.revoked_at = _utc_now()
                await self._record_audit_event(
                    db,
                    event_type="logout",
                    request=request,
                    user_profile_id=session_row.user_profile_id,
                )
                logger.info("auth_logout_completed", profile_id=session_row.user_profile_id, session_id=session_row.id)
        await db.commit()

    async def request_password_reset(self, db: AsyncSession, *, request: Request, email: str) -> None:
        await self.supabase_client.request_password_reset(
            email=email,
            redirect_to=self.settings.auth_password_reset_redirect_url,
        )
        await self._record_audit_event(
            db,
            event_type="password_reset_requested",
            request=request,
            detail="password_reset_requested",
            metadata_json={"email": email},
        )
        await db.commit()
        logger.info("auth_password_reset_requested", client_ip=_client_ip(request))

    async def get_authenticated_user(self, db: AsyncSession, *, request: Request) -> AuthenticatedUser | None:
        token = request.cookies.get(self.settings.app_session_cookie_name)
        if not token:
            return None

        now = _utc_now()
        session_row = await db.scalar(
            select(AppSession).where(
                AppSession.session_token_hash == _hash_session_token(token),
                AppSession.revoked_at.is_(None),
                AppSession.expires_at > now,
            )
        )
        if session_row is None:
            return None

        profile = await db.get(UserProfile, session_row.user_profile_id)
        if profile is None or not profile.is_active:
            return None

        return await self._build_authenticated_user(db, profile=profile, session_row=session_row)

    async def update_preferences(
        self,
        db: AsyncSession,
        *,
        auth: AuthenticatedUser,
        payload: dict[str, Any],
    ) -> AuthenticatedUser:
        preferences = auth.preferences

        if "risk_profile" in payload:
            preferences.risk_profile = payload["risk_profile"] or preferences.risk_profile
        if "auto_send" in payload and payload["auto_send"] is not None:
            preferences.auto_send = bool(payload["auto_send"]) and preferences.whatsapp_confirmed and auth.plan_code.lower() in set(self.settings.whatsapp_allowed_plan_codes)
        if "audio_duration" in payload and payload["audio_duration"] is not None:
            preferences.audio_duration = int(payload["audio_duration"])
        if "video_duration" in payload and payload["video_duration"] is not None:
            preferences.video_duration = int(payload["video_duration"])
        if "level" in payload and payload["level"]:
            preferences.level = str(payload["level"])
        if "style" in payload and payload["style"]:
            preferences.style = str(payload["style"])

        await db.commit()
        return await self._build_authenticated_user(db, profile=auth.profile, session_row=auth.session)


def get_auth_service() -> AuthService:
    return AuthService()
