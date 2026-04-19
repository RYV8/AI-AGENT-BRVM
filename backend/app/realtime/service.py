from __future__ import annotations

from dataclasses import asdict
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.realtime.anomaly import SnapshotCache, detect_intraday_events
from app.realtime.bus import EVENT_BUS
from app.realtime.collector import IntradayCollector
from app.realtime.config import RealtimeConfig
from app.realtime.explainer import RealtimeExplainer
from app.realtime.repository import (
    mark_dispatch,
    store_intraday_snapshot,
    store_realtime_event,
    update_realtime_event_explanation,
)
from app.realtime.session import MarketSessionService
from app.realtime.types import IntradaySnapshot

logger = get_logger(__name__)


class RealtimeEngine:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.config = RealtimeConfig(polling_minutes=max(1, self.settings.realtime_poll_interval_minutes))
        self.session_service = MarketSessionService(self.settings)
        self.collector = IntradayCollector(self.settings.raw_storage_path)
        self.explainer = RealtimeExplainer()
        self.cache = SnapshotCache()
        self.market_tz = ZoneInfo(self.settings.default_market_timezone or "Africa/Abidjan")

    async def _attach_explanation_async(
        self,
        *,
        session_factory: async_sessionmaker[AsyncSession],
        event_id: str,
        event_payload,
    ) -> None:
        explanation = None
        llm_status = "skipped"
        if self.settings.realtime_explain_enabled:
            explanation, llm_status = await self.explainer.explain(
                event_payload,
                profile=self.settings.realtime_llm_profile,
            )

        async with session_factory() as session:
            await update_realtime_event_explanation(
                session,
                event_id=event_id,
                llm_explanation=explanation,
                llm_status=llm_status,
            )
            await mark_dispatch(
                session,
                event_id=event_id,
                channel="llm_explainer",
                status="sent" if llm_status == "ok" else "failed",
                error_message=None if llm_status == "ok" else "llm_unavailable_or_failed",
            )

    def _now_market(self) -> datetime:
        return datetime.now(tz=self.market_tz)

    async def run_poll_once(
        self,
        session: AsyncSession,
        *,
        symbols: list[str],
        session_factory: async_sessionmaker[AsyncSession] | None = None,
    ) -> dict:
        if not self.settings.realtime_enabled:
            return {"status": "disabled", "events": 0, "snapshots": 0}

        now = self._now_market()
        if not await self.session_service.is_market_open_db(session, now):
            logger.info("realtime_poll_skipped_market_closed", timestamp=now.isoformat())
            return {"status": "market_closed", "events": 0, "snapshots": 0}

        total_snapshots = 0
        total_events = 0

        for symbol in symbols:
            snapshot, errors = await self.collector.collect_symbol(symbol, now=now)
            if snapshot is None:
                logger.warning("realtime_symbol_collect_failed", symbol=symbol, errors=errors)
                continue

            db_snapshot = await store_intraday_snapshot(session, snapshot=snapshot)
            total_snapshots += 1

            recent = self.cache.recent(symbol)
            events = detect_intraday_events(snapshot, recent=recent, thresholds=self.config.thresholds)
            self.cache.push(snapshot)

            for event in events:
                db_event = await store_realtime_event(
                    session,
                    payload=event,
                    llm_explanation=None,
                    llm_status="pending" if self.settings.realtime_explain_enabled else "skipped",
                )

                await EVENT_BUS.publish(event, explanation=None)
                await mark_dispatch(session, event_id=db_event.id, channel="event_bus", status="sent")
                if self.settings.realtime_explain_enabled and session_factory is not None:
                    import asyncio

                    asyncio.create_task(
                        self._attach_explanation_async(
                            session_factory=session_factory,
                            event_id=db_event.id,
                            event_payload=event,
                        )
                    )
                total_events += 1

            logger.info(
                "realtime_snapshot_processed",
                symbol=symbol,
                snapshot_id=db_snapshot.id,
                generated_events=len(events),
                snapshot=asdict(snapshot),
            )

        return {
            "status": "ok",
            "events": total_events,
            "snapshots": total_snapshots,
            "polling_minutes": self.config.polling_minutes,
            "timezone": str(self.market_tz),
        }
