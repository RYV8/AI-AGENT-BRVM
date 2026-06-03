from __future__ import annotations

from datetime import date, datetime, timezone
from types import SimpleNamespace
import uuid

from fastapi.testclient import TestClient

from app.api.deps import ServiceContainer, get_services
from app.auth.deps import require_authenticated_user
from app.auth.service import AuthenticatedUser
from app.analytics.schemas import (
    AnalysisInput,
    DividendInputs,
    FinancialInputs,
    LiquidityInputs,
    SentimentInputs,
    TechnicalInputs,
    ValuationInputs,
)
from app.analytics.service import AnalyticsService
from app.db.base import Base
from app.db.models import AnalysisReport, AnalysisRun, UserPreference, UserProfile
from app.db.session import get_db_session
from app.ingestion.repository import sync_source_registry, upsert_company_universe
from app.main import create_app
from app.orchestrator.schemas import ChatAnswer, EvidenceCitation, ResearchWebOutput
from app.orchestrator.types import profile_for_mode


class _StubOrchestrator:
    async def chat_grounded(self, *, session, ticker: str, question: str) -> ChatAnswer:  # noqa: ARG002
        return ChatAnswer(
            answer=f"Reponse pour {ticker}: {question}",
            citations=[
                EvidenceCitation(
                    citation_id="Q1",
                    source_domain="brvm.org",
                    excerpt="Extrait interne cite pour la reponse.",
                    evidence_type="internal_rag",
                )
            ],
            model_metadata={"model": "unit-test-model", "profile": "route_short"},
        )

    async def research_web(self, *, ticker: str, question: str) -> ResearchWebOutput:  # noqa: ARG002
        return ResearchWebOutput(
            summary="Synthese externe isolee du scoring automatique.",
            findings=["Point externe 1", "Point externe 2"],
            external_sources=[
                EvidenceCitation(
                    citation_id="W1",
                    source_domain="research_web",
                    excerpt="Source externe de test.",
                    evidence_type="research_web",
                )
            ],
            model_metadata={"model": "unit-test-model", "isolated_from_scoring": True},
        )


class _QuotaAwareOrchestrator:
    async def run_analysis(
        self,
        *,
        session,
        mode,
        payload,
        second_opinion=False,
        requested_by_profile_id=None,
    ):  # noqa: ANN001
        run_id = f"quota-{uuid.uuid4()}"
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        session.add(
            AnalysisRun(
                id=run_id,
                requested_by_profile_id=requested_by_profile_id,
                company_symbol=payload.symbol,
                mode=mode.value,
                profile=profile_for_mode(mode),
                status="completed",
                prompt_version="orchestrator-v1",
                deterministic_score=64.0,
                deterministic_recommendation="ATTENDRE",
                deterministic_confidence=0.71,
                data_coverage=payload.data_coverage,
                caps_json={"caps_applied": []},
                red_flags_json={"red_flags": []},
                model_used="unit-test-model",
                provider_used="openai",
                llm_attempts=1,
                fallback_count=0,
                second_opinion_used=second_opinion,
                started_at=now,
                completed_at=now,
            )
        )
        session.add(
            AnalysisReport(
                analysis_run_id=run_id,
                company_symbol=payload.symbol,
                report_json={"recommendation": "ATTENDRE"},
                markdown_report="# Rapport\n\nContenu test.",
                recommendation="ATTENDRE",
                score=64.0,
                confidence=0.71,
                model_used="unit-test-model",
                provider_used="openai",
            )
        )
        await session.commit()
        return SimpleNamespace(analysis_id=run_id)


def _fake_auth(*, email: str = "analyst@example.com") -> AuthenticatedUser:
    profile = UserProfile(
        id="test-analyst-profile",
        supabase_user_id="supabase-analyst",
        email=email,
        full_name="Analyst User",
        is_active=True,
    )
    preferences = UserPreference(id="test-analyst-preferences", user_profile_id=profile.id)
    return AuthenticatedUser(profile=profile, roles=["standard"], plan_code="standard", preferences=preferences)


def _build_app(
    sqlite_async_session_factory,
    *,
    auth: AuthenticatedUser | None = None,
    services: ServiceContainer | None = None,
):
    app = create_app()

    async def _override_db():
        async with sqlite_async_session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = _override_db
    if auth is not None:
        app.dependency_overrides[require_authenticated_user] = lambda: auth
    if services is not None:
        app.dependency_overrides[get_services] = lambda: services
    return app


async def _seed_data(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with sqlite_async_session_factory() as session:
        await sync_source_registry(session)
        await upsert_company_universe(
            session,
            symbol="SNTS",
            company_name="Sonatel",
            sector="Telecom",
            source_domain="brvm.org",
        )

        service = AnalyticsService()
        payload = AnalysisInput(
            symbol="SNTS",
            data_coverage=0.82,
            financial=FinancialInputs(
                profit_margin=0.15,
                return_on_equity=0.19,
                debt_to_equity=0.4,
                interest_coverage=5.5,
                cash_conversion=1.02,
                stability_score=0.8,
            ),
            valuation=ValuationInputs(
                pe_ratio=10.5,
                pb_ratio=1.5,
                ev_ebitda=6.2,
                margin_of_safety=0.12,
                sector_relative_percentile=45,
            ),
            dividend=DividendInputs(
                dividend_yield=0.06,
                payout_ratio=0.42,
                growth_years=6,
                continuity_ratio=0.89,
            ),
            liquidity=LiquidityInputs(
                avg_daily_volume=120000,
                trading_frequency_ratio=0.8,
                depth_score=0.7,
                is_critical=False,
            ),
            technical=TechnicalInputs(
                trend_score=0.62,
                volatility_score=0.66,
                relative_position_score=0.61,
            ),
            sentiment=SentimentInputs(sentiment_score=0.1, recency_days=5),
            growth_capital_score=65,
            measured_fields={"revenue": 10},
            estimated_fields={"sentiment_proxy": 0.1},
            missing_fields=["free_float"],
        )
        await service.evaluate_and_persist(session, payload=payload, as_of_date=date(2026, 4, 20))


async def _seed_completed_analysis(sqlite_async_session_factory) -> str:
    run_id = "123e4567-e89b-12d3-a456-426614174000"
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    async with sqlite_async_session_factory() as session:
        session.add(
            AnalysisRun(
                id=run_id,
                company_symbol="SNTS",
                mode="analysis_standard",
                profile="report_standard",
                status="completed",
                prompt_version="orchestrator-v1",
                deterministic_score=64.0,
                deterministic_recommendation="ATTENDRE",
                deterministic_confidence=0.71,
                data_coverage=0.82,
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
                analysis_run_id=run_id,
                company_symbol="SNTS",
                report_json={"recommendation": "ATTENDRE"},
                markdown_report="# Rapport\n\nContenu test.",
                recommendation="ATTENDRE",
                score=64.0,
                confidence=0.71,
                model_used="gpt-5.4",
                provider_used="openai",
            )
        )
        await session.commit()

    return run_id


async def test_v1_companies_endpoint(sqlite_async_session_factory) -> None:
    await _seed_data(sqlite_async_session_factory)
    app = _build_app(sqlite_async_session_factory)

    with TestClient(app) as client:
        response = client.get("/api/v1/companies")

    assert response.status_code == 200
    data = response.json()
    assert data["pagination"]["total"] >= 1
    assert any(item["symbol"] == "SNTS" for item in data["items"])


async def test_v1_analysis_run_endpoint_uses_deterministic_fallback_without_llm_provider(sqlite_async_session_factory, monkeypatch) -> None:
    await _seed_data(sqlite_async_session_factory)
    monkeypatch.setenv("OPENAI_COMPAT_BASE_URL", "")
    monkeypatch.setenv("OPENAI_COMPAT_API_KEY", "")
    monkeypatch.setenv("EXTERNAL_CONFIGURATION_PATH", "/tmp/brvm-missing-config.txt")

    app = _build_app(sqlite_async_session_factory, auth=_fake_auth())

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/analyses/run",
            json={
                "mode": "analysis_standard",
                "payload": {
                    "symbol": "SNTS",
                    "data_coverage": 0.75,
                    "financial": {},
                    "valuation": {},
                    "dividend": {},
                    "liquidity": {},
                    "technical": {},
                    "sentiment": {},
                },
            },
        )

    assert response.status_code == 201
    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["model"] == "deterministic_fallback"
    assert payload["provider"] == "internal"
    assert payload["report_json"]["model_metadata"]["fallback_reason"] == "llm_unavailable"
    assert payload["citations"]


async def test_v1_analysis_run_enforces_free_quota(sqlite_async_session_factory) -> None:
    await _seed_data(sqlite_async_session_factory)
    app = _build_app(
        sqlite_async_session_factory,
        auth=_fake_auth(),
        services=ServiceContainer(orchestrator=_QuotaAwareOrchestrator()),
    )

    payload = {
        "mode": "analysis_standard",
        "payload": {
            "symbol": "SNTS",
            "data_coverage": 0.75,
            "financial": {},
            "valuation": {},
            "dividend": {},
            "liquidity": {},
            "technical": {},
            "sentiment": {},
        },
    }

    with TestClient(app) as client:
        responses = [client.post("/api/v1/analyses/run", json=payload) for _ in range(3)]
        blocked = client.post("/api/v1/analyses/run", json=payload)

    assert all(response.status_code == 201 for response in responses)
    assert blocked.status_code == 403
    blocked_payload = blocked.json()
    assert blocked_payload["detail"]["error"] == "analysis_quota_exhausted"
    assert "3 analyses gratuites" in blocked_payload["detail"]["message"]


async def test_v1_analysis_list_endpoint(sqlite_async_session_factory) -> None:
    await _seed_data(sqlite_async_session_factory)
    run_id = await _seed_completed_analysis(sqlite_async_session_factory)

    unauthenticated_app = _build_app(sqlite_async_session_factory)
    with TestClient(unauthenticated_app) as client:
        unauthorized = client.get("/api/v1/analyses?page=1&page_size=10")

    assert unauthorized.status_code == 401

    app = _build_app(sqlite_async_session_factory, auth=_fake_auth())
    with TestClient(app) as client:
        response = client.get("/api/v1/analyses?page=1&page_size=10")

    assert response.status_code == 200
    data = response.json()
    assert data["pagination"]["total"] >= 1
    assert any(item["analysis_id"] == run_id for item in data["items"])


async def test_v1_chat_and_research_web_endpoints(sqlite_async_session_factory) -> None:
    await _seed_data(sqlite_async_session_factory)
    app = _build_app(
        sqlite_async_session_factory,
        auth=_fake_auth(),
        services=ServiceContainer(orchestrator=_StubOrchestrator()),
    )

    with TestClient(app) as client:
        chat_response = client.post(
            "/api/v1/chat",
            json={"ticker": "SNTS", "question": "Quels risques ressortent?"},
        )
        research_response = client.post(
            "/api/v1/research/web",
            json={"ticker": "SNTS", "question": "Actualites recentes?"},
        )

    assert chat_response.status_code == 200
    chat_payload = chat_response.json()
    assert "Reponse pour SNTS" in chat_payload["answer"]
    assert len(chat_payload["citations"]) == 1
    assert chat_payload["citations"][0]["citation_id"] == "Q1"

    assert research_response.status_code == 200
    research_payload = research_response.json()
    assert research_payload["summary"].startswith("Synthese externe")
    assert len(research_payload["findings"]) == 2
    assert research_payload["external_sources"][0]["evidence_type"] == "research_web"
    assert research_payload["model_metadata"]["isolated_from_scoring"] is True


async def test_v1_analysis_detail_includes_model_metadata_fields(sqlite_async_session_factory) -> None:
    await _seed_data(sqlite_async_session_factory)
    run_id = await _seed_completed_analysis(sqlite_async_session_factory)
    app = _build_app(sqlite_async_session_factory, auth=_fake_auth())

    with TestClient(app) as client:
        response = client.get(f"/api/v1/analyses/{run_id}")

    assert response.status_code == 200
    payload = response.json()
    assert payload["profile"] == "report_standard"
    assert payload["prompt_version"] == "orchestrator-v1"


async def test_v1_admin_routes_require_secret(sqlite_async_session_factory) -> None:
    await _seed_data(sqlite_async_session_factory)
    app = _build_app(sqlite_async_session_factory)

    with TestClient(app) as client:
        response = client.post("/api/v1/admin/jobs/reindex", json={})

    assert response.status_code == 401
