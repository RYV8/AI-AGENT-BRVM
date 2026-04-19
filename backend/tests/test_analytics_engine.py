from __future__ import annotations

from app.analytics.recommendation import RecommendationEngine
from app.analytics.schemas import (
    AnalysisInput,
    DividendInputs,
    FinancialInputs,
    LiquidityInputs,
    SentimentInputs,
    TechnicalInputs,
    ValuationInputs,
)


def _payload(data_coverage: float = 0.9, liquidity_critical: bool = False) -> AnalysisInput:
    return AnalysisInput(
        symbol="SNTS",
        data_coverage=data_coverage,
        financial=FinancialInputs(
            profit_margin=0.18,
            return_on_equity=0.21,
            debt_to_equity=0.45,
            interest_coverage=6.0,
            cash_conversion=1.1,
            stability_score=0.8,
        ),
        valuation=ValuationInputs(
            pe_ratio=9.0,
            pb_ratio=1.4,
            ev_ebitda=5.5,
            margin_of_safety=0.2,
            sector_relative_percentile=35,
        ),
        dividend=DividendInputs(
            dividend_yield=0.07,
            payout_ratio=0.5,
            growth_years=6,
            continuity_ratio=0.9,
        ),
        liquidity=LiquidityInputs(
            avg_daily_volume=120000,
            trading_frequency_ratio=0.85,
            depth_score=0.7,
            is_critical=liquidity_critical,
        ),
        technical=TechnicalInputs(
            trend_score=0.7,
            volatility_score=0.65,
            relative_position_score=0.72,
        ),
        sentiment=SentimentInputs(sentiment_score=0.2, recency_days=5),
        growth_capital_score=68,
        measured_fields={"revenue": 1},
        estimated_fields={"sentiment": 1},
        missing_fields=[],
    )


def test_recommendation_is_stable_for_same_input() -> None:
    engine = RecommendationEngine()
    payload = _payload()

    first = engine.evaluate(payload)
    second = engine.evaluate(payload)

    assert first.score == second.score
    assert first.recommendation == second.recommendation


def test_cap_donnees_insuffisantes() -> None:
    engine = RecommendationEngine()
    result = engine.evaluate(_payload(data_coverage=0.4))

    assert result.recommendation == "DONNEES_INSUFFISANTES"
    assert "coverage_lt_0_60" in result.caps_applied


def test_liquidity_cap_applies() -> None:
    engine = RecommendationEngine()
    result = engine.evaluate(_payload(liquidity_critical=True))

    assert result.recommendation in {"ACHAT_PRUDENT", "ATTENDRE", "NE_PAS_ACHETER"}
    assert "liquidity_critical_cap" in result.caps_applied


def test_red_flag_cap_attendre() -> None:
    engine = RecommendationEngine()
    payload = _payload()
    payload = AnalysisInput(**{**payload.__dict__, "governance_red_flag": True})

    result = engine.evaluate(payload)
    assert result.recommendation in {"ATTENDRE", "NE_PAS_ACHETER"}
    assert "governance_red_flag_cap" in result.caps_applied


def test_accounting_cap_attendre() -> None:
    engine = RecommendationEngine()
    payload = _payload()
    payload = AnalysisInput(**{**payload.__dict__, "accounting_incoherence": True})

    result = engine.evaluate(payload)
    assert result.recommendation in {"ATTENDRE", "NE_PAS_ACHETER"}
    assert "accounting_incoherence_cap" in result.caps_applied
