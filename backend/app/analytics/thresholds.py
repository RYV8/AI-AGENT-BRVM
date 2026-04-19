from __future__ import annotations

WEIGHTS = {
    "financial_quality": 0.30,
    "valuation": 0.25,
    "dividend": 0.15,
    "growth_capital": 0.10,
    "liquidity_marketability": 0.10,
    "technical_regime": 0.05,
    "sentiment_context": 0.05,
}

MIN_DATA_COVERAGE = 0.60

RECOMMENDATION_THRESHOLDS = {
    "ACHETER": 75.0,
    "ACHAT_PRUDENT": 65.0,
    "ATTENDRE": 50.0,
}

RECOMMENDATION_ORDER = [
    "NE_PAS_ACHETER",
    "ATTENDRE",
    "ACHAT_PRUDENT",
    "ACHETER",
]
