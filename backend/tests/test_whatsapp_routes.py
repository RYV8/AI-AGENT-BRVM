from __future__ import annotations

from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.auth.deps import require_authenticated_user
from app.auth.service import AuthenticatedUser
from app.db.base import Base
from app.db.models import AnalysisReport, AnalysisRun, ListedCompany, UserPreference, UserProfile, WhatsAppMessage
from app.db.session import get_db_session
from app.main import create_app


async def _create_schema(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def _seed_user(
    sqlite_async_session_factory,
    *,
    profile_id: str,
    email: str,
) -> None:
    async with sqlite_async_session_factory() as session:
        session.add(
            UserProfile(
                id=profile_id,
                supabase_user_id=f"supabase-{profile_id}",
                email=email,
                full_name="Test User",
                is_active=True,
            )
        )
        session.add(
            UserPreference(
                id=f"prefs-{profile_id}",
                user_profile_id=profile_id,
                risk_profile="equilibre",
                auto_send=False,
            )
        )
        await session.commit()


async def _seed_completed_analysis(
    sqlite_async_session_factory,
    *,
    analysis_id: str,
    profile_id: str,
    symbol: str = "SNTS",
    company_name: str = "Sonatel",
) -> None:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    async with sqlite_async_session_factory() as session:
        session.add(
            ListedCompany(
                id=f"company-{symbol.lower()}",
                symbol=symbol,
                company_name=company_name,
                sector="Telecom",
                country="Senegal",
                source_domain="brvm.org",
                is_active=True,
            )
        )
        session.add(
            AnalysisRun(
                id=analysis_id,
                requested_by_profile_id=profile_id,
                company_symbol=symbol,
                mode="analysis_standard",
                profile="report_standard",
                status="completed",
                prompt_version="orchestrator-v1",
                deterministic_score=78.0,
                deterministic_recommendation="ACHETER",
                deterministic_confidence=0.74,
                data_coverage=0.85,
                caps_json={"caps_applied": []},
                red_flags_json={"red_flags": []},
                model_used="gpt-5.4",
                provider_used="openai",
                llm_attempts=1,
                fallback_count=0,
                second_opinion_used=False,
                started_at=now,
                completed_at=now,
            )
        )
        session.add(
            AnalysisReport(
                analysis_run_id=analysis_id,
                company_symbol=symbol,
                report_json={
                    "positive_factors": [
                        {"title": "Cash-flow", "detail": "Generation de cash reguliere."},
                        {"title": "Dividende", "detail": "Politique de distribution lisible."},
                    ],
                    "risks": [
                        {"title": "Regulation", "detail": "Le cadre telecom reste a surveiller."},
                    ],
                },
                markdown_report="# Sonatel\n\nTrajectoire robuste avec une distribution visible.",
                recommendation="ACHETER",
                score=78.0,
                confidence=0.74,
                model_used="gpt-5.4",
                provider_used="openai",
            )
        )
        await session.commit()


def _build_auth(
    *,
    profile_id: str,
    email: str,
    plan_code: str,
) -> AuthenticatedUser:
    profile = UserProfile(
        id=profile_id,
        supabase_user_id=f"supabase-{profile_id}",
        email=email,
        full_name="Test User",
        is_active=True,
    )
    preferences = UserPreference(
        id=f"prefs-{profile_id}",
        user_profile_id=profile_id,
        risk_profile="equilibre",
        auto_send=False,
    )
    return AuthenticatedUser(
        profile=profile,
        roles=["standard"] if plan_code != "pro" else ["standard", "pro"],
        plan_code=plan_code,
        preferences=preferences,
    )


def _build_app(sqlite_async_session_factory, *, auth: AuthenticatedUser):
    app = create_app()

    async def _override_db():
        async with sqlite_async_session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = _override_db
    app.dependency_overrides[require_authenticated_user] = lambda: auth
    return app


async def test_whatsapp_verification_start_and_confirm_flow(sqlite_async_session_factory) -> None:
    profile_id = "wa-user-investisseur"
    email = "investisseur@example.com"
    await _create_schema(sqlite_async_session_factory)
    await _seed_user(sqlite_async_session_factory, profile_id=profile_id, email=email)

    app = _build_app(
        sqlite_async_session_factory,
        auth=_build_auth(profile_id=profile_id, email=email, plan_code="investisseur"),
    )

    with TestClient(app) as client:
        start_response = client.post(
            "/api/v1/whatsapp/verification/start",
            json={"phone_number": "+221 77 000 00 12", "consent": True},
        )
        assert start_response.status_code == 200
        start_data = start_response.json()
        assert start_data["challenge_id"]
        assert start_data["debug_code"]
        assert start_data["account"]["verification_status"] == "pending_verification"
        assert start_data["account"]["plan_allowed"] is True

        confirm_response = client.post(
            "/api/v1/whatsapp/verification/confirm",
            json={"challenge_id": start_data["challenge_id"], "code": start_data["debug_code"]},
        )
        assert confirm_response.status_code == 200
        confirm_data = confirm_response.json()
        assert confirm_data["account"]["verified"] is True
        assert confirm_data["account"]["can_send_messages"] is True

        overview_response = client.get("/api/v1/whatsapp/me")
        assert overview_response.status_code == 200
        overview_data = overview_response.json()
        assert overview_data["account"]["verification_status"] == "verified"
        assert overview_data["account"]["phone_number"] == "+221770000012"
        assert overview_data["history"] == []

    async with sqlite_async_session_factory() as session:
        preferences = await session.scalar(
            select(UserPreference).where(UserPreference.user_profile_id == profile_id)
        )
        assert preferences is not None
        assert preferences.whatsapp_number == "+221770000012"
        assert preferences.whatsapp_confirmed is True


async def test_whatsapp_verification_rejects_standard_plan(sqlite_async_session_factory) -> None:
    profile_id = "wa-user-standard"
    email = "standard@example.com"
    await _create_schema(sqlite_async_session_factory)
    await _seed_user(sqlite_async_session_factory, profile_id=profile_id, email=email)

    app = _build_app(
        sqlite_async_session_factory,
        auth=_build_auth(profile_id=profile_id, email=email, plan_code="standard"),
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/whatsapp/verification/start",
            json={"phone_number": "+221770000099", "consent": True},
        )
        assert response.status_code == 403
        assert response.json()["detail"]["error"] == "whatsapp_plan_upgrade_required"

        overview_response = client.get("/api/v1/whatsapp/me")
        assert overview_response.status_code == 200
        assert overview_response.json()["account"]["plan_allowed"] is False


async def test_whatsapp_send_pack_requires_verified_number(sqlite_async_session_factory) -> None:
    profile_id = "wa-user-unverified"
    email = "no-whatsapp@example.com"
    analysis_id = "analysis-no-whatsapp"
    await _create_schema(sqlite_async_session_factory)
    await _seed_user(sqlite_async_session_factory, profile_id=profile_id, email=email)
    await _seed_completed_analysis(
        sqlite_async_session_factory,
        analysis_id=analysis_id,
        profile_id=profile_id,
    )

    app = _build_app(
        sqlite_async_session_factory,
        auth=_build_auth(profile_id=profile_id, email=email, plan_code="investisseur"),
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/whatsapp/send-pack",
            json={"analysis_id": analysis_id, "asset_types": ["text", "audio"], "trigger": "manual"},
        )
        assert response.status_code == 400
        assert response.json()["detail"]["error"] == "whatsapp_not_verified"


async def test_whatsapp_send_pack_persists_delivery_history(sqlite_async_session_factory) -> None:
    profile_id = "wa-user-send-pack"
    email = "send-pack@example.com"
    analysis_id = "analysis-send-pack"
    await _create_schema(sqlite_async_session_factory)
    await _seed_user(sqlite_async_session_factory, profile_id=profile_id, email=email)
    await _seed_completed_analysis(
        sqlite_async_session_factory,
        analysis_id=analysis_id,
        profile_id=profile_id,
    )

    app = _build_app(
        sqlite_async_session_factory,
        auth=_build_auth(profile_id=profile_id, email=email, plan_code="investisseur"),
    )

    with TestClient(app) as client:
        start_response = client.post(
            "/api/v1/whatsapp/verification/start",
            json={"phone_number": "+2250700000012", "consent": True},
        )
        start_data = start_response.json()
        confirm_response = client.post(
            "/api/v1/whatsapp/verification/confirm",
            json={"challenge_id": start_data["challenge_id"], "code": start_data["debug_code"]},
        )
        assert confirm_response.status_code == 200

        send_response = client.post(
            "/api/v1/whatsapp/send-pack",
            json={"analysis_id": analysis_id, "asset_types": ["text", "audio"], "trigger": "manual"},
        )
        assert send_response.status_code == 200
        send_data = send_response.json()
        assert send_data["delivery"]["status"] == "sent"
        assert send_data["delivery"]["ticker"] == "SNTS"
        assert send_data["delivery"]["trigger"] == "manual"
        assert send_data["delivery"]["assets"] == ["text", "audio"]

        overview_response = client.get("/api/v1/whatsapp/me")
        assert overview_response.status_code == 200
        overview_data = overview_response.json()
        assert len(overview_data["history"]) == 1
        assert overview_data["history"][0]["status"] == "sent"
        assert overview_data["history"][0]["provider_status"] == "sent"

    async with sqlite_async_session_factory() as session:
        rows = (
            await session.scalars(
                select(WhatsAppMessage).where(WhatsAppMessage.user_profile_id == profile_id)
            )
        ).all()
        assert len(rows) == 1
        assert rows[0].analysis_run_id == analysis_id
        assert rows[0].provider_status == "sent"
