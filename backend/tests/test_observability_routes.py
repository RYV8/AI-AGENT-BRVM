from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.db.base import Base
from app.db.models import AnalysisRun, AppSession, AuthAuditEvent, UserProfile
from app.db.session import get_db_session
from app.main import create_app


async def _create_schema(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


def _build_client(sqlite_async_session_factory, tmp_path: Path, monkeypatch) -> TestClient:
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("SERVICE_API_SECRET", "ops-secret")
    monkeypatch.setenv("EXTERNAL_CONFIGURATION_PATH", str(tmp_path / "missing_Configuration.txt"))
    monkeypatch.setenv("MARKET_SCHEDULE_PATH", str(tmp_path / "missing_market_calendar.json"))
    get_settings.cache_clear()

    app = create_app()

    async def _override_db():
        async with sqlite_async_session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = _override_db
    return TestClient(app)


async def _seed_metrics(sqlite_async_session_factory) -> None:
    now = datetime.now(timezone.utc)
    async with sqlite_async_session_factory() as session:
        profile = UserProfile(
            supabase_user_id="supabase-user-1",
            email="awa@example.com",
            full_name="Awa Diop",
            is_active=True,
        )
        session.add(profile)
        await session.flush()

        session.add(
            AppSession(
                user_profile_id=profile.id,
                session_token_hash="token-active",
                user_agent="pytest",
                ip_address="127.0.0.1",
                expires_at=now + timedelta(days=2),
            )
        )
        session.add(
            AppSession(
                user_profile_id=profile.id,
                session_token_hash="token-revoked",
                user_agent="pytest",
                ip_address="127.0.0.1",
                expires_at=now + timedelta(days=1),
                revoked_at=now - timedelta(hours=2),
            )
        )

        for index in range(10):
            session.add(
                AuthAuditEvent(
                    user_profile_id=profile.id,
                    event_type="login",
                    event_status="failed",
                    detail="invalid_credentials",
                    created_at=now - timedelta(minutes=index + 1),
                )
            )

        session.add(
            AuthAuditEvent(
                user_profile_id=profile.id,
                event_type="login",
                event_status="success",
                created_at=now - timedelta(hours=1),
            )
        )
        session.add(
            AuthAuditEvent(
                user_profile_id=profile.id,
                event_type="signup",
                event_status="success",
                created_at=now - timedelta(hours=3),
            )
        )
        session.add(
            AuthAuditEvent(
                user_profile_id=profile.id,
                event_type="logout",
                event_status="success",
                created_at=now - timedelta(hours=2),
            )
        )
        session.add(
            AuthAuditEvent(
                user_profile_id=profile.id,
                event_type="password_reset_requested",
                event_status="success",
                created_at=now - timedelta(hours=4),
            )
        )
        session.add(
            AnalysisRun(
                requested_by_profile_id=profile.id,
                company_symbol="SNTCI",
                mode="analysis_standard",
                profile="route_short",
                status="completed",
                prompt_version="v1",
                deterministic_score=68.0,
                deterministic_recommendation="ACHETER",
                deterministic_confidence=0.84,
                data_coverage=0.91,
                model_used="claude-sonnet-4-6",
                provider_used="anthropic",
                llm_latency_ms=1234,
                llm_input_tokens=1200,
                llm_output_tokens=280,
                llm_estimated_cost_usd=0.021,
                llm_attempts=2,
                fallback_count=1,
                second_opinion_used=False,
                metadata_json={
                    "budget_guardrail_applied": True,
                    "budget_exceeded": True,
                    "second_opinion_blocked_by_budget": True,
                },
                started_at=now - timedelta(hours=1),
                completed_at=now - timedelta(hours=1, minutes=-2),
            )
        )
        await session.commit()


async def test_observability_summary_requires_service_secret(sqlite_async_session_factory, tmp_path: Path, monkeypatch) -> None:
    await _create_schema(sqlite_async_session_factory)
    await _seed_metrics(sqlite_async_session_factory)

    client = _build_client(sqlite_async_session_factory, tmp_path, monkeypatch)
    response = client.get("/api/v1/admin/observability/summary")

    assert response.status_code == 401
    assert response.json()["detail"]["error"] == "service_secret_invalid"


async def test_observability_summary_reports_auth_and_llm_metrics(sqlite_async_session_factory, tmp_path: Path, monkeypatch) -> None:
    await _create_schema(sqlite_async_session_factory)
    await _seed_metrics(sqlite_async_session_factory)

    client = _build_client(sqlite_async_session_factory, tmp_path, monkeypatch)
    response = client.get(
        "/api/v1/admin/observability/summary",
        headers={"X-Service-Secret": "ops-secret"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["auth"]["login_failed_15m"] == 10
    assert payload["auth"]["signup_24h"] == 1
    assert payload["sessions"]["active"] == 1
    assert payload["sessions"]["revoked_24h"] == 1
    assert payload["llm"]["analysis_runs_24h"] == 1
    assert payload["llm"]["fallback_runs_24h"] == 1
    assert payload["llm"]["budget_guardrail_runs_24h"] == 1
    assert payload["llm"]["budget_exceeded_runs_24h"] == 1
    assert payload["llm"]["second_opinion_blocked_24h"] == 1
    assert payload["llm"]["provider_usage_24h"] == [{"provider": "anthropic", "count": 1}]
    assert any(alert["key"] == "auth.failed_login_spike" and alert["triggered"] for alert in payload["alerts"])
    assert any(alert["key"] == "llm.fallback_activity" and alert["triggered"] for alert in payload["alerts"])
