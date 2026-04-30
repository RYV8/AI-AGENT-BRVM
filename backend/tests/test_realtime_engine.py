from __future__ import annotations

import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.core.config import Settings
from app.db.base import Base
from app.db.models import CompanySnapshot, DailyFactor, RealtimeEvent
from app.ingestion.repository import sync_source_registry
from app.realtime.service import RealtimeEngine
from app.realtime.types import IntradaySnapshot


class _FakeCollector:
    async def collect_symbol(self, symbol: str, *, now: datetime):
        return (
            IntradaySnapshot(
                company_symbol=symbol,
                snapshot_time=now,
                last_price=110.0,
                cumulative_volume=3000,
                source_domain="sikafinance.com",
                day_change_pct=5.0,
            ),
            [],
        )


class _FakeExplainer:
    async def explain(self, event, profile: str = "route_short"):
        return "explication courte", "ok"


def _settings() -> Settings:
    return Settings(
        realtime_enabled=True,
        realtime_poll_interval_minutes=5,
        realtime_explain_enabled=True,
        default_market_timezone="Africa/Abidjan",
        brvm_session_open="09:00",
        brvm_session_close="15:30",
    )


async def test_realtime_engine_generates_events_with_llm_fallback_safe(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with sqlite_async_session_factory() as session:
        await sync_source_registry(session)

        realtime = RealtimeEngine(settings=_settings())
        realtime.collector = _FakeCollector()
        realtime.explainer = _FakeExplainer()

        class _AlwaysOpen:
            async def is_market_open_db(self, session, now=None):
                return True

        realtime.session_service = _AlwaysOpen()
        realtime._now_market = lambda: datetime(2026, 4, 20, 10, 5, tzinfo=ZoneInfo("Africa/Abidjan"))

        result = await realtime.run_poll_once(session, symbols=["SNTS"])
        assert result["status"] == "ok"
        assert result["events"] >= 1

        rows = (await session.scalars(select(RealtimeEvent))).all()
        assert len(rows) >= 1
        assert await session.scalar(select(DailyFactor)) is not None
        assert await session.scalar(select(CompanySnapshot)) is not None


async def test_realtime_engine_handles_llm_unavailable(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with sqlite_async_session_factory() as session:
        await sync_source_registry(session)

        realtime = RealtimeEngine(settings=_settings())
        realtime.collector = _FakeCollector()

        class _FailingExplainer:
            async def explain(self, event, profile: str = "route_short"):
                return None, "failed"

        realtime.explainer = _FailingExplainer()

        class _AlwaysOpen:
            async def is_market_open_db(self, session, now=None):
                return True

        realtime.session_service = _AlwaysOpen()
        realtime._now_market = lambda: datetime(2026, 4, 20, 10, 15, tzinfo=ZoneInfo("Africa/Abidjan"))

        result = await realtime.run_poll_once(
            session,
            symbols=["SNTS"],
            session_factory=sqlite_async_session_factory,
        )
        assert result["status"] == "ok"
        assert result["events"] >= 1

        await asyncio.sleep(0.2)

        rows = (await session.scalars(select(RealtimeEvent))).all()
        assert any(row.llm_status in {"pending", "failed", "ok"} for row in rows)
