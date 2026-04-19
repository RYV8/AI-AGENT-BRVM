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
from app.analytics.snapshots import build_company_snapshot


def test_snapshot_contains_measured_estimated_missing() -> None:
    payload = AnalysisInput(
        symbol="SNTS",
        data_coverage=0.88,
        financial=FinancialInputs(profit_margin=0.1),
        valuation=ValuationInputs(pe_ratio=10),
        dividend=DividendInputs(dividend_yield=0.05),
        liquidity=LiquidityInputs(avg_daily_volume=50000),
        technical=TechnicalInputs(trend_score=0.6),
        sentiment=SentimentInputs(sentiment_score=0.1),
        growth_capital_score=55,
        measured_fields={"revenue": 1000},
        estimated_fields={"sentiment_proxy": 0.1},
        missing_fields=["free_float"],
    )

    result = RecommendationEngine().evaluate(payload)
    snapshot = build_company_snapshot(result, payload)

    assert "revenue" in snapshot["measured"]
    assert "sentiment_proxy" in snapshot["estimated"]
    assert "free_float" in snapshot["missing"]
