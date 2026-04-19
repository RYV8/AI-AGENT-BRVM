from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from app.core.config import Settings
from app.realtime.session import MarketSessionService


def _settings() -> Settings:
    return Settings(
        default_market_timezone="Africa/Abidjan",
        brvm_session_open="09:00",
        brvm_session_close="15:30",
    )


def test_market_open_inside_hours() -> None:
    service = MarketSessionService(_settings())
    now = datetime(2026, 4, 20, 10, 15, tzinfo=ZoneInfo("Africa/Abidjan"))
    assert service.is_market_open(now) is True


def test_market_closed_outside_hours_and_weekend() -> None:
    service = MarketSessionService(_settings())
    early = datetime(2026, 4, 20, 8, 30, tzinfo=ZoneInfo("Africa/Abidjan"))
    weekend = datetime(2026, 4, 19, 11, 0, tzinfo=ZoneInfo("Africa/Abidjan"))

    assert service.is_market_open(early) is False
    assert service.is_market_open(weekend) is False
