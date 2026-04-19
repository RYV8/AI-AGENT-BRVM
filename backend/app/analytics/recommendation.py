from __future__ import annotations

from . import factors
from app.analytics.schemas import AnalysisInput, FactorScores, RecommendationResult
from app.analytics.thresholds import MIN_DATA_COVERAGE, RECOMMENDATION_ORDER, RECOMMENDATION_THRESHOLDS, WEIGHTS


def _base_recommendation(score: float) -> str:
    if score >= RECOMMENDATION_THRESHOLDS["ACHETER"]:
        return "ACHETER"
    if score >= RECOMMENDATION_THRESHOLDS["ACHAT_PRUDENT"]:
        return "ACHAT_PRUDENT"
    if score >= RECOMMENDATION_THRESHOLDS["ATTENDRE"]:
        return "ATTENDRE"
    return "NE_PAS_ACHETER"


def _apply_recommendation_cap(current: str, cap: str) -> str:
    if current == "DONNEES_INSUFFISANTES" or cap == "DONNEES_INSUFFISANTES":
        return "DONNEES_INSUFFISANTES"

    current_rank = RECOMMENDATION_ORDER.index(current)
    cap_rank = RECOMMENDATION_ORDER.index(cap)
    return RECOMMENDATION_ORDER[min(current_rank, cap_rank)]


def _confidence_from_coverage(data_coverage: float, missing_count: int) -> float:
    missing_penalty = min(0.35, missing_count * 0.03)
    confidence = max(0.05, min(0.98, data_coverage * 0.95 - missing_penalty))
    return round(confidence, 4)


class RecommendationEngine:
    def __init__(self, weights: dict[str, float] | None = None) -> None:
        self.weights = weights or dict(WEIGHTS)

    def evaluate(self, payload: AnalysisInput) -> RecommendationResult:
        scores = FactorScores(
            financial_quality=factors.financial_quality_score(payload.financial),
            valuation=factors.valuation_score(payload.valuation),
            dividend=factors.dividend_score(payload.dividend),
            growth_capital=factors.growth_capital_score(payload.growth_capital_score),
            liquidity_marketability=factors.liquidity_marketability_score(payload.liquidity),
            technical_regime=factors.technical_regime_score(payload.technical),
            sentiment_context=factors.sentiment_context_score(payload.sentiment),
        )

        weighted_score = (
            scores.financial_quality * self.weights["financial_quality"]
            + scores.valuation * self.weights["valuation"]
            + scores.dividend * self.weights["dividend"]
            + scores.growth_capital * self.weights["growth_capital"]
            + scores.liquidity_marketability * self.weights["liquidity_marketability"]
            + scores.technical_regime * self.weights["technical_regime"]
            + scores.sentiment_context * self.weights["sentiment_context"]
        )

        recommendation = _base_recommendation(weighted_score)
        caps_applied: list[str] = []
        red_flags: list[str] = []

        if payload.data_coverage < MIN_DATA_COVERAGE:
            caps_applied.append("coverage_lt_0_60")
            recommendation = "DONNEES_INSUFFISANTES"

        if payload.liquidity.is_critical and recommendation != "DONNEES_INSUFFISANTES":
            caps_applied.append("liquidity_critical_cap")
            recommendation = _apply_recommendation_cap(recommendation, "ACHAT_PRUDENT")
            red_flags.append("liquidity_critical")

        if payload.accounting_incoherence and recommendation != "DONNEES_INSUFFISANTES":
            caps_applied.append("accounting_incoherence_cap")
            recommendation = _apply_recommendation_cap(recommendation, "ATTENDRE")
            red_flags.append("accounting_incoherence")

        if payload.governance_red_flag and recommendation != "DONNEES_INSUFFISANTES":
            caps_applied.append("governance_red_flag_cap")
            recommendation = _apply_recommendation_cap(recommendation, "ATTENDRE")
            red_flags.append("governance_red_flag")

        confidence = _confidence_from_coverage(payload.data_coverage, len(payload.missing_fields))

        return RecommendationResult(
            symbol=payload.symbol,
            score=round(weighted_score, 2),
            recommendation=recommendation,
            confidence=confidence,
            factor_scores=scores,
            caps_applied=caps_applied,
            data_coverage=payload.data_coverage,
            red_flags=red_flags,
        )
