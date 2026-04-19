from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class FinancialInputs:
    profit_margin: float | None = None
    return_on_equity: float | None = None
    debt_to_equity: float | None = None
    interest_coverage: float | None = None
    cash_conversion: float | None = None
    stability_score: float | None = None


@dataclass(frozen=True)
class ValuationInputs:
    pe_ratio: float | None = None
    pb_ratio: float | None = None
    ev_ebitda: float | None = None
    margin_of_safety: float | None = None
    sector_relative_percentile: float | None = None


@dataclass(frozen=True)
class DividendInputs:
    dividend_yield: float | None = None
    payout_ratio: float | None = None
    growth_years: int | None = None
    continuity_ratio: float | None = None


@dataclass(frozen=True)
class LiquidityInputs:
    avg_daily_volume: float | None = None
    trading_frequency_ratio: float | None = None
    depth_score: float | None = None
    is_critical: bool = False


@dataclass(frozen=True)
class TechnicalInputs:
    trend_score: float | None = None
    volatility_score: float | None = None
    relative_position_score: float | None = None


@dataclass(frozen=True)
class SentimentInputs:
    sentiment_score: float | None = None
    recency_days: int | None = None


@dataclass(frozen=True)
class AnalysisInput:
    symbol: str
    data_coverage: float
    financial: FinancialInputs
    valuation: ValuationInputs
    dividend: DividendInputs
    liquidity: LiquidityInputs
    technical: TechnicalInputs
    sentiment: SentimentInputs
    growth_capital_score: float | None = None
    accounting_incoherence: bool = False
    governance_red_flag: bool = False
    measured_fields: dict[str, float | int | str] = field(default_factory=dict)
    estimated_fields: dict[str, float | int | str] = field(default_factory=dict)
    missing_fields: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class FactorScores:
    financial_quality: float
    valuation: float
    dividend: float
    growth_capital: float
    liquidity_marketability: float
    technical_regime: float
    sentiment_context: float


@dataclass(frozen=True)
class RecommendationResult:
    symbol: str
    score: float
    recommendation: str
    confidence: float
    factor_scores: FactorScores
    caps_applied: list[str]
    data_coverage: float
    red_flags: list[str]
