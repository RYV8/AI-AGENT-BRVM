from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.auth.deps import get_current_authenticated_user, require_authenticated_user
from app.auth.service import AuthenticatedUser
from app.db.base import Base
from app.db.models import InvestorProfileAssessment, TrainingTrack, UserPreference, UserProfile
from app.db.session import get_db_session
from app.main import create_app


async def _create_schema(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


def _fake_auth(*, email: str = "test-user@example.com") -> AuthenticatedUser:
    profile = UserProfile(
        id="test-profile",
        supabase_user_id="supabase-test-user",
        email=email,
        full_name="Test User",
        is_active=True,
    )
    preferences = UserPreference(id="test-preferences", user_profile_id=profile.id)
    return AuthenticatedUser(profile=profile, roles=["standard"], plan_code="standard", preferences=preferences)


def _build_client(sqlite_async_session_factory, auth: AuthenticatedUser | None = None) -> TestClient:
    app = create_app()

    async def _override_db():
        async with sqlite_async_session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = _override_db
    if auth is not None:
        app.dependency_overrides[require_authenticated_user] = lambda: auth
        app.dependency_overrides[get_current_authenticated_user] = lambda: auth
    return TestClient(app)


async def test_academy_tracks_endpoint_auto_seeds(sqlite_async_session_factory) -> None:
    await _create_schema(sqlite_async_session_factory)

    async with sqlite_async_session_factory() as session:
        initial_track_count = int((await session.scalar(select(func.count()).select_from(TrainingTrack))) or 0)

    assert initial_track_count == 0

    with _build_client(sqlite_async_session_factory) as client:
        response = client.get("/api/v1/app/academy/tracks")

    assert response.status_code == 200
    data = response.json()
    assert data["user_key"] == "invite"
    assert len(data["tracks"]) == 3
    assert data["tracks"][0]["slug"] == "debutant"
    first_course = data["tracks"][0]["courses"][0]
    assert first_course["slug"] == "fondations-brvm"
    assert first_course["lesson_count"] == 5
    assert first_course["validation_resource_count"] == 0

    async with sqlite_async_session_factory() as session:
        track_count = int((await session.scalar(select(func.count()).select_from(TrainingTrack))) or 0)

    assert track_count == 3


async def test_academy_progress_updates_dashboard(sqlite_async_session_factory) -> None:
    await _create_schema(sqlite_async_session_factory)

    with _build_client(sqlite_async_session_factory) as client:
        unauthorized = client.get("/api/v1/app/academy/courses/premiers-ordres")

    assert unauthorized.status_code == 401

    with _build_client(sqlite_async_session_factory, auth=_fake_auth(email="academy.user@example.com")) as client:
        course_response = client.get("/api/v1/app/academy/courses/premiers-ordres")
        assert course_response.status_code == 200
        course = course_response.json()
        first_lesson = course["lessons"][0]

        progress_response = client.post(
            f"/api/v1/app/academy/progress/lessons/{first_lesson['id']}",
            json={"status": "completed", "completion_percent": 100},
        )

        assert progress_response.status_code == 200
        progress_data = progress_response.json()
        assert progress_data["lesson_progress"]["status"] == "completed"
        assert progress_data["course_progress"]["completion_percent"] == 20.0

        dashboard_response = client.get("/api/v1/app/academy/dashboard")

    assert dashboard_response.status_code == 200
    dashboard = dashboard_response.json()
    assert dashboard["summary"]["courses_started"] == 1
    assert dashboard["summary"]["lessons_completed"] == 1
    assert dashboard["continue_learning"]["lesson_slug"] == "diversification-et-ordres"


async def test_investor_profile_assessment_can_be_taken_without_account(sqlite_async_session_factory) -> None:
    await _create_schema(sqlite_async_session_factory)

    payload = {
        "horizon": "moins_2",
        "reaction": "vendre",
        "objective": "dividendes",
        "budget_share": "moins_10",
        "liquidity": "evite",
        "style": "revenu_regulier",
    }

    with _build_client(sqlite_async_session_factory) as client:
        latest_response = client.get("/api/v1/app/academy/investor-profile-assessment/latest")
        assert latest_response.status_code == 200
        assert latest_response.json()["latest_assessment"] is None

        submit_response = client.post("/api/v1/app/academy/investor-profile-assessment", json=payload)

    assert submit_response.status_code == 200
    submit_data = submit_response.json()
    assert submit_data["saved"] is False
    assert submit_data["risk_profile"] == "prudent"
    assert submit_data["recommendations"][0]["slug"] == "fondations-brvm"
    assert submit_data["recommendations"][1]["slug"] == "premiers-ordres"

    async with sqlite_async_session_factory() as session:
        assessment_count = int((await session.scalar(select(func.count()).select_from(InvestorProfileAssessment))) or 0)

    assert assessment_count == 0


async def test_investor_profile_assessment_saves_profile_and_preferences(sqlite_async_session_factory) -> None:
    await _create_schema(sqlite_async_session_factory)

    payload = {
        "horizon": "de_2_a_5",
        "reaction": "attendre",
        "objective": "equilibre",
        "budget_share": "de_10_a_20",
        "liquidity": "petite_ligne",
        "style": "croissance",
    }

    with _build_client(sqlite_async_session_factory, auth=_fake_auth(email="academy.user@example.com")) as client:
        submit_response = client.post("/api/v1/app/academy/investor-profile-assessment", json=payload)
        assert submit_response.status_code == 200
        submit_data = submit_response.json()
        assert submit_data["saved"] is True
        assert submit_data["risk_profile"] == "equilibre"
        assert submit_data["investment_style"] == "croissance"

        latest_response = client.get("/api/v1/app/academy/investor-profile-assessment/latest")

    assert latest_response.status_code == 200
    latest_data = latest_response.json()["latest_assessment"]
    assert latest_data is not None
    assert latest_data["saved"] is True
    assert latest_data["score"] == 10
    assert latest_data["risk_profile"] == "equilibre"
    assert latest_data["recommendations"][0]["slug"] == "lecture-financiere"

    async with sqlite_async_session_factory() as session:
        assessment = await session.scalar(select(InvestorProfileAssessment))
        preferences = await session.scalar(select(UserPreference).where(UserPreference.user_profile_id == "test-profile"))

    assert assessment is not None
    assert assessment.assessment_json["risk_profile"] == "equilibre"
    assert preferences is not None
    assert preferences.risk_profile == "equilibre"


async def test_academy_lesson_resources_keep_videos_external_and_supports_internal(sqlite_async_session_factory) -> None:
    await _create_schema(sqlite_async_session_factory)

    with _build_client(sqlite_async_session_factory, auth=_fake_auth(email="academy.user@example.com")) as client:
        response = client.get("/api/v1/app/academy/courses/fondations-brvm/lessons/ecosysteme-brvm")

    assert response.status_code == 200
    lesson = response.json()
    resources = {resource["title"]: resource for resource in lesson["resources"]}

    assert resources["Video d'introduction a la BRVM"]["url"].startswith("https://www.youtube.com/")
    assert resources["Fiche memoire BRVM"]["url"].startswith("/app/academie/supports/")
    assert resources["Fiche memoire BRVM"]["resource_type"] == "file"


async def test_academy_course_detail_exposes_validation_resources(sqlite_async_session_factory) -> None:
    await _create_schema(sqlite_async_session_factory)

    with _build_client(sqlite_async_session_factory, auth=_fake_auth(email="academy.user@example.com")) as client:
        response = client.get("/api/v1/app/academy/courses/premiers-ordres")

    assert response.status_code == 200
    course = response.json()
    assert course["course"]["validation_resource_count"] == 2

    final_lesson = course["lessons"][-1]
    resources = {resource["title"]: resource for resource in final_lesson["resources"]}
    assert resources["Quiz final debutant"]["is_validation_resource"] is True
    assert resources["Simulation du premier achat complet"]["is_validation_resource"] is True
