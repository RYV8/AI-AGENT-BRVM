from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from app.realtime.anomaly import detect_intraday_events
from app.realtime.types import IntradaySnapshot, IntradayThresholds


def _snapshot(price: float, volume: int, day_change: float | None, minute: int) -> IntradaySnapshot:
    return IntradaySnapshot(
        company_symbol="SNTS",
        snapshot_time=datetime(2026, 4, 20, 10, minute, tzinfo=ZoneInfo("Africa/Abidjan")),
        last_price=price,
        cumulative_volume=volume,
        source_domain="sikafinance.com",
        day_change_pct=day_change,
    )


def test_price_and_volume_thresholds_generate_events() -> None:
    thresholds = IntradayThresholds(
        price_change_pct_info=2.0,
        price_change_pct_warn=4.0,
        price_change_pct_critical=7.5,
        volume_spike_ratio_warn=2.0,
        volume_spike_ratio_critical=3.5,
        breakout_ratio=0.03,
    )
    recent = [_snapshot(100.0, 1000, 0.2, 0), _snapshot(101.0, 1200, 0.8, 5)]
    current = _snapshot(105.5, 4200, 5.5, 10)

    events = detect_intraday_events(current, recent=recent, thresholds=thresholds)
    kinds = {item.event_type for item in events}

    assert "price_change" in kinds
    assert "volume_spike" in kinds


def test_breakout_detection() -> None:
    thresholds = IntradayThresholds(breakout_ratio=0.02)
    recent = [_snapshot(100.0, 1000, 0.1, 0), _snapshot(101.0, 1100, 0.2, 5)]
    current = _snapshot(104.0, 1150, 1.5, 10)
    events = detect_intraday_events(current, recent=recent, thresholds=thresholds)
    assert any(item.event_type == "breakout_up" for item in events)
