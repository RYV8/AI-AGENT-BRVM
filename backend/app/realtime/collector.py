from __future__ import annotations

from datetime import datetime

from app.ingestion.collectors import BRVMCollector, SikaFinanceCollector
from app.ingestion.gaps import GapRecorder
from app.ingestion.http import IngestionHTTPClient
from app.ingestion.raw_store import RawPayloadStore
from app.realtime.types import IntradaySnapshot


class IntradayCollector:
    """Low-frequency intraday collector using approved BRVM + fallback sources."""

    def __init__(self, raw_storage_path: str) -> None:
        client = IngestionHTTPClient()
        raw_store = RawPayloadStore(raw_storage_path)
        gap_recorder = GapRecorder(f"{raw_storage_path}/gaps/gaps.jsonl")
        self.brvm = BRVMCollector(http_client=client, raw_store=raw_store, gap_recorder=gap_recorder)
        self.sika = SikaFinanceCollector(http_client=client, raw_store=raw_store, gap_recorder=gap_recorder)

    async def collect_symbol(self, symbol: str, *, now: datetime) -> tuple[IntradaySnapshot | None, list[str]]:
        errors: list[str] = []

        records, brvm_outcome = await self.brvm.collect_prices(symbol=symbol, start_date=now.date(), end_date=now.date())
        if records:
            record = records[-1]
            return (
                IntradaySnapshot(
                    company_symbol=symbol,
                    snapshot_time=now,
                    last_price=float(record.close_price),
                    cumulative_volume=record.volume,
                    source_domain=record.source_domain,
                    day_change_pct=None,
                ),
                errors,
            )

        errors.extend(brvm_outcome.errors)
        records, sika_outcome = await self.sika.collect_prices(company_symbol=symbol)
        if records:
            record = records[-1]
            day_change_pct = None
            if float(record.open_price) > 0:
                day_change_pct = ((float(record.close_price) / float(record.open_price)) - 1) * 100
            return (
                IntradaySnapshot(
                    company_symbol=symbol,
                    snapshot_time=now,
                    last_price=float(record.close_price),
                    cumulative_volume=record.volume,
                    source_domain=record.source_domain,
                    day_change_pct=day_change_pct,
                ),
                errors,
            )

        errors.extend(sika_outcome.errors)
        return None, errors
