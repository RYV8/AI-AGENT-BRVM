from __future__ import annotations

from datetime import datetime, time
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.db.models import MarketCalendar


def _parse_hhmm(value: str) -> time:
    hour, minute = value.split(":", 1)
    return time(hour=int(hour), minute=int(minute))


class MarketSessionService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.tz = ZoneInfo(self.settings.default_market_timezone or "Africa/Abidjan")
        self.session_open = _parse_hhmm(self.settings.brvm_session_open or "09:00")
        self.session_close = _parse_hhmm(self.settings.brvm_session_close or "15:30")

    def now_market(self) -> datetime:
        return datetime.now(tz=self.tz)

    def is_market_open(self, now: datetime | None = None) -> bool:
        current = (now or self.now_market()).astimezone(self.tz)
        # BRVM session is Monday-Friday based on market calendar defaults.
        if current.weekday() >= 5:
            return False

        current_time = current.timetz().replace(tzinfo=None)
        return self.session_open <= current_time <= self.session_close

    async def is_market_open_db(self, session: AsyncSession, now: datetime | None = None) -> bool:
        current = (now or self.now_market()).astimezone(self.tz)
        calendar_row = await session.scalar(select(MarketCalendar).where(MarketCalendar.market_date == current.date()))
        if calendar_row is None:
            return self.is_market_open(current)

        if not calendar_row.is_open:
            return False

        open_time = calendar_row.open_time or self.session_open
        close_time = calendar_row.close_time or self.session_close
        current_time = current.timetz().replace(tzinfo=None)
        return open_time <= current_time <= close_time
