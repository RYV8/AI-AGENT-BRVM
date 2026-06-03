from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.db.session import get_session_factory
from app.ingestion.backfill import MVP_UNIVERSE_FALLBACK
from app.realtime.service import RealtimeEngine

settings = get_settings()
configure_logging(settings.log_level)
logger = get_logger(__name__)
ROOT = Path(__file__).resolve().parents[3]
INCREMENTAL_UPDATE_SCRIPT = ROOT / "scripts" / "run_incremental_update.py"


def _document_refresh_due(last_refresh_at: datetime | None, *, interval_minutes: int) -> bool:
    if interval_minutes <= 0:
        return False
    if last_refresh_at is None:
        return True
    return datetime.now(timezone.utc) - last_refresh_at >= timedelta(minutes=interval_minutes)


def _parse_json_output(output: str) -> dict[str, object] | None:
    stripped = output.strip()
    if not stripped:
        return None
    try:
        parsed = json.loads(stripped)
    except json.JSONDecodeError:
        parsed = None
    if isinstance(parsed, dict):
        return parsed

    lines = stripped.splitlines()
    for idx in range(len(lines) - 1, -1, -1):
        if not lines[idx].lstrip().startswith("{"):
            continue
        candidate = "\n".join(lines[idx:])
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            return parsed
    return None


async def _run_incremental_update(
    updated_after: datetime,
    *,
    embedding_backend: str,
    include_prices: bool,
    include_financials: bool,
) -> dict[str, object]:
    command = [
        sys.executable,
        str(INCREMENTAL_UPDATE_SCRIPT),
        "--updated-after",
        updated_after.isoformat(),
        "--embedding-backend",
        embedding_backend,
    ]
    if not include_prices:
        command.append("--skip-prices")
    if not include_financials:
        command.append("--skip-financials")

    def _execute() -> dict[str, object]:
        completed = subprocess.run(command, check=True, capture_output=True, text=True)
        output = completed.stdout.strip()
        parsed = _parse_json_output(output)
        return parsed if parsed is not None else {"stdout": output, "stderr": completed.stderr.strip()}

    return await asyncio.to_thread(_execute)


async def main() -> None:
    session_factory = get_session_factory()
    engine = RealtimeEngine(settings)
    symbols = [item.symbol for item in MVP_UNIVERSE_FALLBACK]

    logger.info(
        "scheduler_started",
        environment=settings.app_env,
        timezone=settings.default_market_timezone,
        realtime_poll_minutes=settings.realtime_poll_interval_minutes,
        document_refresh_minutes=settings.document_refresh_interval_minutes,
    )
    last_document_refresh_at: datetime | None = None
    last_price_refresh_at: datetime | None = None
    last_financial_refresh_at: datetime | None = None
    while True:
        try:
            async with session_factory() as session:
                result = await engine.run_poll_once(session, symbols=symbols, session_factory=session_factory)
            logger.info("scheduler_realtime_tick", **result)
        except Exception as exc:
            logger.exception("scheduler_realtime_tick_failed", error=str(exc))

        try:
            if settings.document_refresh_enabled and _document_refresh_due(
                last_document_refresh_at,
                interval_minutes=settings.document_refresh_interval_minutes,
            ):
                updated_after = (
                    last_document_refresh_at
                    or datetime.now(timezone.utc) - timedelta(minutes=max(1, settings.document_refresh_interval_minutes))
                )
                include_prices = _document_refresh_due(
                    last_price_refresh_at,
                    interval_minutes=settings.price_refresh_interval_minutes,
                )
                include_financials = _document_refresh_due(
                    last_financial_refresh_at,
                    interval_minutes=settings.financial_refresh_interval_minutes,
                )
                refresh_result = await _run_incremental_update(
                    updated_after,
                    embedding_backend=settings.local_embedding_backend,
                    include_prices=include_prices,
                    include_financials=include_financials,
                )
                logger.info(
                    "scheduler_incremental_update_tick",
                    include_prices=include_prices,
                    include_financials=include_financials,
                    **refresh_result,
                )
                last_document_refresh_at = datetime.now(timezone.utc)
                if include_prices:
                    last_price_refresh_at = last_document_refresh_at
                if include_financials:
                    last_financial_refresh_at = last_document_refresh_at
        except Exception as exc:
            logger.exception("scheduler_incremental_update_failed", error=str(exc))

        await asyncio.sleep(max(60, settings.realtime_poll_interval_minutes * 60))


if __name__ == "__main__":
    asyncio.run(main())
