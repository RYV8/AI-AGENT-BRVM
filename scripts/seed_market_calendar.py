#!/usr/bin/env python3
from __future__ import annotations

import asyncio
import json
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

from sqlalchemy import delete, select

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.core.config import get_settings
from app.db.models import MarketCalendar
from app.db.session import get_session_factory


def _parse_hhmm(value: str) -> time:
    parsed = datetime.strptime(value, "%H:%M")
    return time(hour=parsed.hour, minute=parsed.minute)


def _load_schedule() -> dict:
    settings = get_settings()
    path = Path(settings.market_schedule_path)
    if not path.exists():
        return {
            "timezone": settings.default_market_timezone or "Africa/Abidjan",
            "default_session": {
                "open": settings.brvm_session_open or "09:00",
                "close": settings.brvm_session_close or "15:30",
            },
            "weekdays": {
                "monday": True,
                "tuesday": True,
                "wednesday": True,
                "thursday": True,
                "friday": True,
                "saturday": False,
                "sunday": False,
            },
            "holidays": [],
        }
    return json.loads(path.read_text(encoding="utf-8"))


def _bool_weekdays(schedule: dict) -> dict[int, bool]:
    raw = schedule.get("weekdays") or {}
    return {
        0: bool(raw.get("monday", True)),
        1: bool(raw.get("tuesday", True)),
        2: bool(raw.get("wednesday", True)),
        3: bool(raw.get("thursday", True)),
        4: bool(raw.get("friday", True)),
        5: bool(raw.get("saturday", False)),
        6: bool(raw.get("sunday", False)),
    }


async def seed_calendar(start_year: int, end_year: int, truncate: bool) -> dict[str, int | str]:
    if end_year < start_year:
        raise ValueError("end_year must be greater than or equal to start_year")

    schedule = _load_schedule()
    timezone = schedule.get("timezone") or "Africa/Abidjan"
    default_session = schedule.get("default_session") or {}
    open_time = _parse_hhmm(str(default_session.get("open") or "09:00"))
    close_time = _parse_hhmm(str(default_session.get("close") or "15:30"))
    weekdays = _bool_weekdays(schedule)
    holidays = {date.fromisoformat(item) for item in schedule.get("holidays", [])}

    factory = get_session_factory()
    async with factory() as session:
        if truncate:
            await session.execute(delete(MarketCalendar))
            await session.commit()

        inserted = 0
        current = date(start_year, 1, 1)
        end = date(end_year, 12, 31)

        while current <= end:
            existing = await session.scalar(select(MarketCalendar).where(MarketCalendar.market_date == current))
            is_open = weekdays[current.weekday()] and current not in holidays

            if existing is None:
                session.add(
                    MarketCalendar(
                        market_date=current,
                        is_open=is_open,
                        open_time=open_time if is_open else None,
                        close_time=close_time if is_open else None,
                        timezone=timezone,
                        notes="seeded_from_market_schedule",
                    )
                )
                inserted += 1
            else:
                existing.is_open = is_open
                existing.open_time = open_time if is_open else None
                existing.close_time = close_time if is_open else None
                existing.timezone = timezone
                existing.notes = "seeded_from_market_schedule"

            current += timedelta(days=1)

        await session.commit()

    return {
        "start_year": start_year,
        "end_year": end_year,
        "inserted_or_updated": inserted,
        "timezone": timezone,
    }


def parse_args() -> tuple[int, int, bool]:
    import argparse

    parser = argparse.ArgumentParser(description="Seed BRVM market calendar from market_schedule_path")
    parser.add_argument("--start-year", type=int, default=date.today().year - 10)
    parser.add_argument("--end-year", type=int, default=date.today().year + 2)
    parser.add_argument("--truncate", action="store_true")
    args = parser.parse_args()
    return args.start_year, args.end_year, args.truncate


if __name__ == "__main__":
    start_year, end_year, truncate = parse_args()
    result = asyncio.run(seed_calendar(start_year=start_year, end_year=end_year, truncate=truncate))
    print(json.dumps(result, ensure_ascii=True, indent=2))
