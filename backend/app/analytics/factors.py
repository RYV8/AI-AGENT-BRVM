from __future__ import annotations

from app.analytics.schemas import (
    DividendInputs,
    FinancialInputs,
    LiquidityInputs,
    SentimentInputs,
    TechnicalInputs,
    ValuationInputs,
)


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def _avg(values: list[float]) -> float:
    if not values:
        return 0.0
    return sum(values) / len(values)


def financial_quality_score(inputs: FinancialInputs) -> float:
    components: list[float] = []

    if inputs.profit_margin is not None:
        components.append(_clamp(50 + inputs.profit_margin * 150))
    if inputs.return_on_equity is not None:
        components.append(_clamp(50 + inputs.return_on_equity * 120))
    if inputs.debt_to_equity is not None:
        components.append(_clamp(100 - inputs.debt_to_equity * 40))
    if inputs.interest_coverage is not None:
        components.append(_clamp(inputs.interest_coverage * 12))
    if inputs.cash_conversion is not None:
        components.append(_clamp(50 + (inputs.cash_conversion - 1.0) * 35))
    if inputs.stability_score is not None:
        components.append(_clamp(inputs.stability_score * 100))

    return _avg(components)


def valuation_score(inputs: ValuationInputs) -> float:
    components: list[float] = []

    if inputs.pe_ratio is not None:
        components.append(_clamp(100 - inputs.pe_ratio * 3))
    if inputs.pb_ratio is not None:
        components.append(_clamp(95 - inputs.pb_ratio * 18))
    if inputs.ev_ebitda is not None:
        components.append(_clamp(100 - inputs.ev_ebitda * 4))
    if inputs.margin_of_safety is not None:
        components.append(_clamp(50 + inputs.margin_of_safety * 100))
    if inputs.sector_relative_percentile is not None:
        components.append(_clamp(100 - inputs.sector_relative_percentile))

    return _avg(components)


def dividend_score(inputs: DividendInputs) -> float:
    components: list[float] = []

    if inputs.dividend_yield is not None:
        components.append(_clamp(inputs.dividend_yield * 1000 / 12))
    if inputs.payout_ratio is not None:
        components.append(_clamp(100 - abs(inputs.payout_ratio - 0.45) * 160))
    if inputs.growth_years is not None:
        components.append(_clamp(inputs.growth_years * 8))
    if inputs.continuity_ratio is not None:
        components.append(_clamp(inputs.continuity_ratio * 100))

    return _avg(components)


def growth_capital_score(value: float | None) -> float:
    if value is None:
        return 50.0
    return _clamp(value)


def liquidity_marketability_score(inputs: LiquidityInputs) -> float:
    components: list[float] = []

    if inputs.avg_daily_volume is not None:
        components.append(_clamp((inputs.avg_daily_volume / 100000) * 100))
    if inputs.trading_frequency_ratio is not None:
        components.append(_clamp(inputs.trading_frequency_ratio * 100))
    if inputs.depth_score is not None:
        components.append(_clamp(inputs.depth_score * 100))

    score = _avg(components)
    if inputs.is_critical:
        score = min(score, 35.0)
    return score


def technical_regime_score(inputs: TechnicalInputs) -> float:
    components: list[float] = []

    if inputs.trend_score is not None:
        components.append(_clamp(inputs.trend_score * 100))
    if inputs.volatility_score is not None:
        components.append(_clamp(inputs.volatility_score * 100))
    if inputs.relative_position_score is not None:
        components.append(_clamp(inputs.relative_position_score * 100))

    return _avg(components)


def sentiment_context_score(inputs: SentimentInputs) -> float:
    if inputs.sentiment_score is None:
        return 50.0

    base = _clamp((inputs.sentiment_score + 1) * 50)
    if inputs.recency_days is None:
        return base

    staleness_penalty = min(20.0, max(0.0, (inputs.recency_days - 14) * 0.8))
    return _clamp(base - staleness_penalty)
