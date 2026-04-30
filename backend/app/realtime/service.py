from __future__ import annotations

from dataclasses import asdict
from datetime import datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.ext.asyncio import AsyncSession

from app.analytics.pipeline import build_analysis_input_from_records
from app.analytics.service import AnalyticsService
from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.db.models import Dividend, FinancialStatementLine, MarketPriceDaily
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
        self.analytics_service = AnalyticsService()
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

    async def _refresh_analytics_for_symbol(
        self,
        session: AsyncSession,
        *,
        symbol: str,
        snapshot,
        as_of_date,
    ) -> None:
        statement_rows = list(
            (
                await session.scalars(
                    select(FinancialStatementLine)
                    .where(FinancialStatementLine.company_symbol == symbol)
                    .order_by(FinancialStatementLine.fiscal_year.asc())
                )
            ).all()
        )
        dividend_rows = list(
            (
                await session.scalars(
                    select(Dividend)
                    .where(Dividend.company_symbol == symbol)
                    .order_by(Dividend.fiscal_year.asc())
                )
            ).all()
        )
        price_rows = list(
            (
                await session.scalars(
                    select(MarketPriceDaily)
                    .where(
                        MarketPriceDaily.company_symbol == symbol,
                        MarketPriceDaily.trade_date < as_of_date,
                    )
                    .order_by(MarketPriceDaily.trade_date.asc())
                )
            ).all()
        )

        synthetic_price = SimpleNamespace(
            company_symbol=symbol,
            trade_date=as_of_date,
            open_price=snapshot.last_price,
            high_price=snapshot.last_price,
            low_price=snapshot.last_price,
            close_price=snapshot.last_price,
            volume=snapshot.cumulative_volume,
            value_traded=(snapshot.last_price * snapshot.cumulative_volume) if snapshot.cumulative_volume is not None else None,
            source_domain=snapshot.source_domain,
        )
        price_rows.append(synthetic_price)

        payload = build_analysis_input_from_records(
            symbol=symbol,
            statement_rows=statement_rows,
            dividends=dividend_rows,
            price_rows=price_rows,
            as_of_date=as_of_date,
        )
        await self.analytics_service.evaluate_and_persist(session, payload=payload, as_of_date=as_of_date)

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

            try:
                await self._refresh_analytics_for_symbol(
                    session,
                    symbol=symbol,
                    snapshot=snapshot,
                    as_of_date=now.date(),
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning("realtime_analytics_refresh_failed", symbol=symbol, error=str(exc))

        return {
            "status": "ok",
            "events": total_events,
            "snapshots": total_snapshots,
            "polling_minutes": self.config.polling_minutes,
            "timezone": str(self.market_tz),
        }
