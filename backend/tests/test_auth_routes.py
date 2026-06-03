from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.auth.service import AuthService, AuthServiceError, SupabaseUserIdentity, get_auth_service
from app.core.config import Settings
from app.db.base import Base
from app.db.models import AuthAuditEvent, PlanSubscription
from app.db.session import get_db_session
from app.main import create_app


async def _create_schema(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


class _StubSupabaseClient:
    def __init__(self, *, sign_up_has_session: bool = True, login_error: AuthServiceError | None = None):
        self.sign_up_has_session = sign_up_has_session
        self.login_error = login_error
        self.password_reset_email: str | None = None

    async def sign_up(self, *, email: str, password: str, full_name: str) -> tuple[SupabaseUserIdentity, bool]:  # noqa: ARG002
        identity = SupabaseUserIdentity(
            id=f"signup-{email}",
            email=email,
            full_name=full_name,
            avatar_url=None,
            email_verified_at=datetime.now(timezone.utc) if self.sign_up_has_session else None,
        )
        return identity, self.sign_up_has_session

    async def sign_in_password(self, *, email: str, password: str) -> SupabaseUserIdentity:  # noqa: ARG002
        if self.login_error is not None:
            raise self.login_error
        return SupabaseUserIdentity(
            id=f"login-{email}",
            email=email,
            full_name="Awa Diop",
            avatar_url=None,
            email_verified_at=datetime.now(timezone.utc),
        )

    async def request_password_reset(self, *, email: str, redirect_to: str | None) -> None:  # noqa: ARG002
        self.password_reset_email = email


def _build_client(sqlite_async_session_factory, tmp_path: Path, supabase_client: _StubSupabaseClient) -> TestClient:
    settings = Settings(
        app_env="test",
        external_configuration_path=str(tmp_path / "missing_Configuration.txt"),
        market_schedule_path=str(tmp_path / "missing_market_calendar.json"),
        app_session_cookie_secure=False,
    )
    auth_service = AuthService(settings=settings, supabase_client=supabase_client)
    app = create_app()

    async def _override_db():
        async with sqlite_async_session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = _override_db
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    return TestClient(app)


async def test_signup_sets_session_cookie_and_exposes_authenticated_session(sqlite_async_session_factory, tmp_path: Path) -> None:
    await _create_schema(sqlite_async_session_factory)

    with _build_client(sqlite_async_session_factory, tmp_path, _StubSupabaseClient(sign_up_has_session=True)) as client:
        response = client.post(
            "/api/v1/auth/signup",
            json={
                "full_name": "Awa Diop",
                "email": "awa@example.com",
                "password": "password123",
            },
        )

        assert response.status_code == 201
        payload = response.json()
        assert payload["authenticated"] is True
        assert payload["message"] == "signup_completed"
        assert payload["user"]["email"] == "awa@example.com"
        assert payload["preferences"]["risk_profile"] == "equilibre"
        assert "brvm_session=" in (response.headers.get("set-cookie") or "")
        assert "HttpOnly" in (response.headers.get("set-cookie") or "")
        assert "SameSite=lax" in (response.headers.get("set-cookie") or "")

        session_response = client.get("/api/v1/auth/session")
        preferences_response = client.get("/api/v1/auth/preferences")

    assert session_response.status_code == 200
    assert session_response.json()["authenticated"] is True
    assert session_response.json()["user"]["roles"] == ["standard"]
    assert preferences_response.status_code == 200
    assert preferences_response.json()["style"] == "concis"

    async with sqlite_async_session_factory() as session:
        subscription = await session.scalar(
            select(PlanSubscription).where(
                PlanSubscription.user_profile_id == payload["user"]["id"],
                PlanSubscription.plan_code == "standard",
            )
        )

    assert subscription is not None
    assert subscription.quota_json == {"analysis_quota": 3, "analysis_used": 0}

    async with sqlite_async_session_factory() as session:
        signup_audit = await session.scalar(
            select(AuthAuditEvent).where(
                AuthAuditEvent.user_profile_id == payload["user"]["id"],
                AuthAuditEvent.event_type == "signup",
            )
        )

    assert signup_audit is not None
    assert signup_audit.event_status == "success"


async def test_signup_without_provider_session_requests_email_verification(sqlite_async_session_factory, tmp_path: Path) -> None:
    await _create_schema(sqlite_async_session_factory)

    with _build_client(sqlite_async_session_factory, tmp_path, _StubSupabaseClient(sign_up_has_session=False)) as client:
        response = client.post(
            "/api/v1/auth/signup",
            json={
                "full_name": "Awa Diop",
                "email": "awa@example.com",
                "password": "password123",
            },
        )

    assert response.status_code == 201
    payload = response.json()
    assert payload["authenticated"] is False
    assert payload["message"] == "verification_email_sent"
    assert "brvm_session=" not in (response.headers.get("set-cookie") or "")


async def test_login_invalid_credentials_returns_401(sqlite_async_session_factory, tmp_path: Path) -> None:
    await _create_schema(sqlite_async_session_factory)
    supabase_client = _StubSupabaseClient(
        login_error=AuthServiceError(401, "auth_rejected", "Invalid login credentials")
    )

    with _build_client(sqlite_async_session_factory, tmp_path, supabase_client) as client:
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "awa@example.com",
                "password": "password123",
            },
        )

    assert response.status_code == 401
    payload = response.json()
    assert payload["detail"]["error"] == "auth_rejected"
    assert payload["detail"]["message"] == "Invalid login credentials"


async def test_logout_revokes_session_and_protected_preferences_require_auth(sqlite_async_session_factory, tmp_path: Path) -> None:
    await _create_schema(sqlite_async_session_factory)

    with _build_client(sqlite_async_session_factory, tmp_path, _StubSupabaseClient()) as client:
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "awa@example.com",
                "password": "password123",
            },
        )
        assert login_response.status_code == 200
        assert client.get("/api/v1/auth/preferences").status_code == 200

        user_id = login_response.json()["user"]["id"]
        logout_response = client.post("/api/v1/auth/logout")
        session_response = client.get("/api/v1/auth/session")
        preferences_response = client.get("/api/v1/auth/preferences")

    assert logout_response.status_code == 200
    assert logout_response.json()["authenticated"] is False
    assert session_response.status_code == 200
    assert session_response.json()["authenticated"] is False
    assert preferences_response.status_code == 401
    assert preferences_response.json()["detail"]["error"] == "authentication_required"

    async with sqlite_async_session_factory() as session:
        audit_events = (
            await session.scalars(
                select(AuthAuditEvent).where(AuthAuditEvent.user_profile_id == user_id)
            )
        ).all()

    assert {event.event_type for event in audit_events} >= {"login", "logout"}


async def test_logout_rejects_untrusted_browser_origin(sqlite_async_session_factory, tmp_path: Path) -> None:
    await _create_schema(sqlite_async_session_factory)

    with _build_client(sqlite_async_session_factory, tmp_path, _StubSupabaseClient()) as client:
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "awa@example.com",
                "password": "password123",
            },
        )
        assert login_response.status_code == 200

        logout_response = client.post(
            "/api/v1/auth/logout",
            headers={"Origin": "https://evil.example"},
        )
        session_response = client.get("/api/v1/auth/session")

    assert logout_response.status_code == 403
    assert logout_response.json()["detail"]["error"] == "origin_forbidden"
    assert session_response.status_code == 200
    assert session_response.json()["authenticated"] is True


async def test_password_reset_returns_generic_success_message(sqlite_async_session_factory, tmp_path: Path) -> None:
    await _create_schema(sqlite_async_session_factory)
    supabase_client = _StubSupabaseClient()

    with _build_client(sqlite_async_session_factory, tmp_path, supabase_client) as client:
        response = client.post(
            "/api/v1/auth/password/reset",
            json={
                "email": "awa@example.com",
            },
        )

    assert response.status_code == 200
    assert response.json()["message"] == "password_reset_requested"
    assert response.json()["detail"] == "Si le compte existe, un e-mail de reinitialisation a ete envoye."
    assert supabase_client.password_reset_email == "awa@example.com"
