from __future__ import annotations

import asyncio

from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.db.session import get_session_factory
from app.ingestion.backfill import MVP_UNIVERSE_FALLBACK
from app.realtime.service import RealtimeEngine

settings = get_settings()
configure_logging(settings.log_level)
logger = get_logger(__name__)


async def main() -> None:
    session_factory = get_session_factory()
    engine = RealtimeEngine(settings)
    symbols = [item.symbol for item in MVP_UNIVERSE_FALLBACK[:20]]

    logger.info(
        "scheduler_started",
        environment=settings.app_env,
        timezone=settings.default_market_timezone,
        realtime_poll_minutes=settings.realtime_poll_interval_minutes,
    )
    while True:
        try:
            async with session_factory() as session:
                result = await engine.run_poll_once(session, symbols=symbols, session_factory=session_factory)
            logger.info("scheduler_realtime_tick", **result)
        except Exception as exc:
            logger.exception("scheduler_realtime_tick_failed", error=str(exc))

        await asyncio.sleep(max(60, settings.realtime_poll_interval_minutes * 60))


if __name__ == "__main__":
    asyncio.run(main())
