from __future__ import annotations

from app.analytics.schemas import AnalysisInput, RecommendationResult


def build_company_snapshot(result: RecommendationResult, payload: AnalysisInput) -> dict:
    measured = dict(payload.measured_fields)
    estimated = dict(payload.estimated_fields)
    missing = list(payload.missing_fields)

    return {
        "symbol": result.symbol,
        "score": result.score,
        "recommendation": result.recommendation,
        "confidence": result.confidence,
        "data_coverage": result.data_coverage,
        "factor_scores": {
            "financial_quality": result.factor_scores.financial_quality,
            "valuation": result.factor_scores.valuation,
            "dividend": result.factor_scores.dividend,
            "growth_capital": result.factor_scores.growth_capital,
            "liquidity_marketability": result.factor_scores.liquidity_marketability,
            "technical_regime": result.factor_scores.technical_regime,
            "sentiment_context": result.factor_scores.sentiment_context,
        },
        "caps_applied": result.caps_applied,
        "red_flags": result.red_flags,
        "measured": measured,
        "estimated": estimated,
        "missing": missing,
    }
