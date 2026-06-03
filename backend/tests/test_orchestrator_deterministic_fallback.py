from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.analytics.schemas import (
    AnalysisInput,
    DividendInputs,
    FactorScores,
    FinancialInputs,
    LiquidityInputs,
    RecommendationResult,
    SentimentInputs,
    TechnicalInputs,
    ValuationInputs,
)
from app.core.config import Settings
from app.db.base import Base
from app.db.models import AnalysisCitation, AnalysisReport, AnalysisRun
from app.llm.types import ModelSpec
from app.orchestrator.service import AnalysisOrchestrator
from app.orchestrator.types import AnalysisMode


class _FakeAnalyticsService:
    async def evaluate_and_persist(self, session, payload):  # noqa: ANN001, ARG002
        result = RecommendationResult(
            symbol=payload.symbol,
            score=47.0,
            recommendation="ATTENDRE",
            confidence=0.64,
            factor_scores=FactorScores(
                financial_quality=52.0,
                valuation=45.0,
                dividend=48.0,
                growth_capital=43.0,
                liquidity_marketability=44.0,
                technical_regime=49.0,
                sentiment_context=50.0,
            ),
            caps_applied=[],
            data_coverage=payload.data_coverage,
            red_flags=["liquidity_watch"],
        )
        snapshot = {
            "factor_scores": {
                "financial_quality": 52.0,
                "valuation": 45.0,
                "dividend": 48.0,
                "growth_capital": 43.0,
                "liquidity_marketability": 44.0,
                "technical_regime": 49.0,
                "sentiment_context": 50.0,
            },
            "measured": {"revenue": 1000},
            "estimated": {},
            "missing": [],
        }
        return result, snapshot


class _FakeKnowledgeService:
    async def search_cited(self, session, query, filters, persist_citations=True):  # noqa: ANN001, ARG002
        return SimpleNamespace(
            passages=[
                SimpleNamespace(
                    source_document_id=None,
                    chunk_id=None,
                    source_domain="brvm.org",
                    doc_type="rapport_annuel",
                    doc_year=2025,
                    chunk_text="Preuve documentaire interne utilisee pour le fallback deterministe.",
                    score=0.93,
                )
            ]
        )


class _OneShotRouter:
    def fallback_chain(self, profile: str, excluded_models: set[str] | None = None):  # noqa: ARG002
        if profile != "report_standard":
            return []
        if excluded_models and "gpt-invalid" in excluded_models:
            return []
        return [ModelSpec(model_id="gpt-invalid", provider="openai_compat")]


class _InvalidReportProviderFactory:
    def __init__(self) -> None:
        self.calls: list[ModelSpec] = []

    async def chat_completions(self, *, model: ModelSpec, messages, max_tokens=None, temperature=None, extra=None, verify_ssl=None):  # noqa: ANN001, ARG002
        self.calls.append(model)
        invalid_payload = {
            "recommendation": "ATTENDRE",
            "score_global": 47.0,
            "confidence": 0.64,
            "positive_factors": [],
            "risks": [],
            "limitations": [{"text": "forme invalide"}],
            "factor_scores": {"financial_quality": 52.0},
            "citations": [{"citation_id": "C1"}],
            "model_metadata": {"model": model.model_id, "provider": model.provider},
            "disclaimers": ["Aide a la decision uniquement."],
        }
        return {
            "choices": [{"message": {"content": json.dumps(invalid_payload)}}],
            "usage": {"prompt_tokens": 200, "completion_tokens": 80},
        }


@pytest.mark.asyncio
async def test_analysis_completes_with_deterministic_fallback_after_invalid_llm_and_empty_route(
    sqlite_async_session_factory,
    monkeypatch,
) -> None:
    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    settings = Settings(
        app_env="test",
        external_configuration_path="/tmp/missing-config.txt",
        market_schedule_path="/tmp/missing-calendar.json",
    )
    monkeypatch.setattr("app.orchestrator.service.get_settings", lambda: settings)

    provider_factory = _InvalidReportProviderFactory()
    orchestrator = AnalysisOrchestrator(
        analytics_service=_FakeAnalyticsService(),
        knowledge_service=_FakeKnowledgeService(),
        router=_OneShotRouter(),
        provider_factory=provider_factory,
    )
    payload = AnalysisInput(
        symbol="NSBC",
        data_coverage=0.91,
        financial=FinancialInputs(),
        valuation=ValuationInputs(),
        dividend=DividendInputs(),
        liquidity=LiquidityInputs(),
        technical=TechnicalInputs(),
        sentiment=SentimentInputs(),
        missing_fields=[],
    )

    async with sqlite_async_session_factory() as session:
        result = await orchestrator.run_analysis(
            session=session,
            mode=AnalysisMode.ANALYSIS_STANDARD,
            payload=payload,
        )
        run = await session.get(AnalysisRun, result.analysis_id)
        report = await session.scalar(select(AnalysisReport).where(AnalysisReport.analysis_run_id == result.analysis_id))
        citations = list(
            (
                await session.scalars(
                    select(AnalysisCitation).where(AnalysisCitation.analysis_run_id == result.analysis_id)
                )
            ).all()
        )

    assert result.status == "completed"
    assert result.report.recommendation == "ATTENDRE"
    assert result.report.model_metadata["fallback_reason"] == "routing_unavailable_after_invalid_llm"
    assert result.report.citations[0].source_domain == "brvm.org"
    assert len(provider_factory.calls) == 1
    assert run is not None
    assert run.status == "completed"
    assert run.model_used == "gpt-invalid"
    assert run.fallback_count >= 1
    assert report is not None
    assert report.provider_used == "openai_compat"
    assert len(citations) == 1
