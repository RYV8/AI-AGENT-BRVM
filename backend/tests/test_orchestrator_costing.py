from __future__ import annotations

import json
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.analytics.schemas import AnalysisInput, DividendInputs, FactorScores, FinancialInputs, LiquidityInputs, RecommendationResult, SentimentInputs, TechnicalInputs, ValuationInputs
from app.core.config import Settings
from app.db.base import Base
from app.db.models import AnalysisReport, AnalysisRun
from app.orchestrator.costing import budget_for_profile, estimate_llm_cost_usd
from app.orchestrator.service import AnalysisOrchestrator, BUDGET_GUARDRAIL_SECOND_OPINION_NOTICE
from app.orchestrator.types import AnalysisMode
from app.llm.types import ModelSpec


def test_estimate_llm_cost_uses_known_model_rate() -> None:
    cost = estimate_llm_cost_usd(
        model_id="gpt-5.4",
        prompt_tokens=1000,
        completion_tokens=1000,
    )
    assert cost == 0.02


def test_estimate_llm_cost_falls_back_to_default_rate() -> None:
    cost = estimate_llm_cost_usd(
        model_id="unknown-model",
        prompt_tokens=1000,
        completion_tokens=1000,
    )
    assert cost == 0.012


def test_budget_for_profile_mapping() -> None:
    settings = Settings(
        llm_budget_default_usd=0.11,
        llm_budget_report_standard_usd=0.22,
        llm_budget_report_premium_usd=0.55,
        llm_budget_route_short_usd=0.03,
        llm_budget_research_web_usd=0.21,
        llm_budget_extract_fast_usd=0.04,
        llm_budget_long_context_usd=0.33,
    )

    assert budget_for_profile(settings, "report_standard") == 0.22
    assert budget_for_profile(settings, "report_premium") == 0.55
    assert budget_for_profile(settings, "route_short") == 0.03
    assert budget_for_profile(settings, "research_web") == 0.21
    assert budget_for_profile(settings, "extract_fast") == 0.04
    assert budget_for_profile(settings, "long_context") == 0.33
    assert budget_for_profile(settings, "unknown_profile") == 0.11

class _FakeAnalyticsService:
    async def evaluate_and_persist(self, session, payload):  # noqa: ANN001
        result = RecommendationResult(
            symbol=payload.symbol,
            score=62.0,
            recommendation="ATTENDRE",
            confidence=0.71,
            factor_scores=FactorScores(
                financial_quality=64.0,
                valuation=58.0,
                dividend=60.0,
                growth_capital=59.0,
                liquidity_marketability=61.0,
                technical_regime=57.0,
                sentiment_context=56.0,
            ),
            caps_applied=[],
            data_coverage=payload.data_coverage,
            red_flags=[],
        )
        snapshot = {
            "factor_scores": {
                "financial_quality": 64.0,
                "valuation": 58.0,
                "dividend": 60.0,
                "growth_capital": 59.0,
                "liquidity_marketability": 61.0,
                "technical_regime": 57.0,
                "sentiment_context": 56.0,
            },
            "measured": {"revenue": 100},
            "estimated": {},
            "missing": ["free_float"],
        }
        return result, snapshot


class _FakeKnowledgeService:
    async def search_cited(self, session, query, filters, persist_citations=True):  # noqa: ANN001, ARG002
        return SimpleNamespace(
            passages=[
                SimpleNamespace(
                    source_document_id="doc-1",
                    chunk_id="chunk-1",
                    source_domain="brvm.org",
                    doc_type="rapport_annuel",
                    doc_year=2025,
                    chunk_text="Preuve interne pour tester le garde-fou budgetaire.",
                    score=0.91,
                )
            ]
        )


class _FakeBudgetRouter:
    def fallback_chain(self, profile: str, excluded_models: set[str] | None = None):  # noqa: ARG002
        if profile == "report_standard":
            return [ModelSpec(model_id="gpt-5.4-mini", provider="openai_compat")]
        if profile == "report_premium":
            return [ModelSpec(model_id="claude-opus-4-7", provider="anthropic")]
        return [ModelSpec(model_id="gpt-5.4-mini", provider="openai_compat")]


class _FakeBudgetProviderFactory:
    def __init__(self) -> None:
        self.calls: list[ModelSpec] = []

    async def chat_completions(self, *, model: ModelSpec, messages, max_tokens=None, temperature=None, extra=None, verify_ssl=None):  # noqa: ANN001
        self.calls.append(model)
        report_payload = {
            "recommendation": "ATTENDRE",
            "score_global": 62.0,
            "confidence": 0.71,
            "positive_factors": [
                {
                    "title": "Flux stabilises",
                    "detail": "Flux de tresorerie stable sur la periode observee.",
                    "citation_ids": ["C1"],
                }
            ],
            "risks": [
                {
                    "title": "Couverture partielle",
                    "detail": "La couverture documentaire reste incomplete.",
                    "citation_ids": ["C1"],
                }
            ],
            "limitations": ["Le budget LLM impose un usage prudent."],
            "factor_scores": {
                "financial_quality": 64.0,
                "valuation": 58.0,
                "dividend": 60.0,
            },
            "citations": [
                {
                    "citation_id": "C1",
                    "source_domain": "brvm.org",
                    "excerpt": "Preuve interne pour tester le garde-fou budgetaire.",
                    "evidence_type": "internal_rag",
                }
            ],
            "model_metadata": {
                "model": model.model_id,
                "provider": model.provider,
            },
            "disclaimers": ["Aide a la decision uniquement."],
        }
        return {
            "choices": [{"message": {"content": json.dumps(report_payload)}}],
            "usage": {"prompt_tokens": 500, "completion_tokens": 100},
        }


@pytest.mark.asyncio
async def test_budget_guardrail_blocks_second_opinion_when_reserve_exceeds_budget(sqlite_async_session_factory, monkeypatch) -> None:
    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    settings = Settings(
        app_env="test",
        external_configuration_path="/tmp/missing-config.txt",
        market_schedule_path="/tmp/missing-calendar.json",
    )
    monkeypatch.setattr("app.orchestrator.service.get_settings", lambda: settings)
    monkeypatch.setattr("app.orchestrator.service.budget_for_profile", lambda _settings, _profile: 0.003)

    orchestrator = AnalysisOrchestrator(
        analytics_service=_FakeAnalyticsService(),
        knowledge_service=_FakeKnowledgeService(),
        router=_FakeBudgetRouter(),
        provider_factory=_FakeBudgetProviderFactory(),
    )
    payload = AnalysisInput(
        symbol="SNTS",
        data_coverage=0.84,
        financial=FinancialInputs(),
        valuation=ValuationInputs(),
        dividend=DividendInputs(),
        liquidity=LiquidityInputs(),
        technical=TechnicalInputs(),
        sentiment=SentimentInputs(),
        missing_fields=["free_float"],
    )

    async with sqlite_async_session_factory() as session:
        result = await orchestrator.run_analysis(
            session=session,
            mode=AnalysisMode.ANALYSIS_STANDARD,
            payload=payload,
            second_opinion=True,
            requested_by_profile_id="profile-1",
        )
        run = await session.get(AnalysisRun, result.analysis_id)
        report = await session.scalar(select(AnalysisReport).where(AnalysisReport.analysis_run_id == result.analysis_id))

    assert result.status == "completed"
    assert result.report.recommendation == "ATTENDRE"
    assert result.report.model_metadata["budget_guardrail_applied"] is True
    assert result.report.model_metadata["second_opinion_blocked_by_budget"] is True
    assert BUDGET_GUARDRAIL_SECOND_OPINION_NOTICE in result.report.disclaimers
    assert len(orchestrator._provider_factory.calls) == 1
    assert run is not None
    assert run.second_opinion_used is False
    assert run.metadata_json is not None
    assert run.metadata_json["budget_guardrail_applied"] is True
    assert run.metadata_json["second_opinion_blocked_by_budget"] is True
    assert run.metadata_json["budget_notice"] == BUDGET_GUARDRAIL_SECOND_OPINION_NOTICE
    assert run.llm_estimated_cost_usd is not None and run.llm_estimated_cost_usd < 0.003
    assert report is not None

