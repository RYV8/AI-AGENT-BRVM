from __future__ import annotations

from datetime import date
from decimal import Decimal

from app.ingestion.quality import validate_date_range, validate_ohlcv
from app.ingestion.types import PriceRecord


def test_validate_date_range_flags_order_and_span() -> None:
    issues = validate_date_range(date(2026, 1, 1), date(2020, 1, 1), max_years=3)
    codes = {issue.code for issue in issues}
    assert "date_order_invalid" in codes
    assert "date_range_too_wide" in codes


def test_validate_ohlcv_accepts_zero_volume() -> None:
    record = PriceRecord(
        symbol="SNTS",
        trade_date=date(2026, 1, 2),
        open_price=Decimal("100.0"),
        high_price=Decimal("110.0"),
        low_price=Decimal("98.0"),
        close_price=Decimal("108.0"),
        volume=0,
        value_traded=Decimal("0"),
        source_domain="brvm.org",
    )
    assert validate_ohlcv(record) == []
