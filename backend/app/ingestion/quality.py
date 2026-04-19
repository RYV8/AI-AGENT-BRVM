from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.ingestion.types import PriceRecord


@dataclass(frozen=True)
class ValidationIssue:
    code: str
    detail: str


def validate_date_range(start_date: date, end_date: date, max_years: int = 20) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    if end_date < start_date:
        issues.append(ValidationIssue(code="date_order_invalid", detail="end_date is before start_date"))
    year_span = abs(end_date.year - start_date.year)
    if year_span > max_years:
        issues.append(
            ValidationIssue(
                code="date_range_too_wide",
                detail=f"range spans {year_span} years, max allowed is {max_years}",
            )
        )
    return issues


def validate_ohlcv(record: PriceRecord) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []

    open_price: Decimal = record.open_price
    high_price: Decimal = record.high_price
    low_price: Decimal = record.low_price
    close_price: Decimal = record.close_price

    if min(open_price, high_price, low_price, close_price) <= Decimal("0"):
        issues.append(ValidationIssue(code="price_non_positive", detail="OHLC contains non-positive value"))

    if high_price < max(open_price, close_price):
        issues.append(ValidationIssue(code="high_incoherent", detail="high lower than open/close"))

    if low_price > min(open_price, close_price):
        issues.append(ValidationIssue(code="low_incoherent", detail="low higher than open/close"))

    if record.volume is not None and record.volume < 0:
        issues.append(ValidationIssue(code="negative_volume", detail="volume cannot be negative"))

    # Volume can be 0 on BRVM for thinly traded sessions.
    return issues


def classify_source(tier: str) -> str:
    mapping = {
        "tier1": "official",
        "tier2": "secondary",
        "tier3": "news",
    }
    return mapping.get(tier, "secondary")


def source_confidence(tier: str, override: float | None = None) -> float:
    if override is not None:
        return max(0.0, min(1.0, override))
    defaults = {
        "tier1": 0.9,
        "tier2": 0.7,
        "tier3": 0.5,
    }
    return defaults.get(tier, 0.6)
