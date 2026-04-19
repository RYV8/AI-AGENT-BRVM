from __future__ import annotations

from datetime import date
from pathlib import Path

from app.core.logging import get_logger
from app.ingestion.gaps import GapRecorder
from app.ingestion.http import IngestionHTTPClient
from app.ingestion.parsers import (
    UniverseEntry,
    parse_brvm_prices_csv,
    parse_document_links,
    parse_rss_feed,
    parse_sikafinance_prices_html,
    parse_universe_csv,
)
from app.ingestion.quality import validate_date_range, validate_ohlcv
from app.ingestion.raw_store import RawPayloadStore
from app.ingestion.source_registry import get_source
from app.ingestion.types import DocumentRecord, IngestionOutcome, PriceRecord
from app.ingestion.web_search import extract_candidate_urls

logger = get_logger(__name__)


class BRVMCollector:
    def __init__(self, http_client: IngestionHTTPClient, raw_store: RawPayloadStore, gap_recorder: GapRecorder) -> None:
        self.http_client = http_client
        self.raw_store = raw_store
        self.gap_recorder = gap_recorder
        self.source = get_source("brvm.org")

    async def collect_prices(self, symbol: str, start_date: date, end_date: date) -> tuple[list[PriceRecord], IngestionOutcome]:
        outcome = IngestionOutcome(source_domain=self.source.domain, run_type="prices_backfill")
        date_issues = validate_date_range(start_date, end_date)
        if date_issues:
            for issue in date_issues:
                outcome.add_error(f"{issue.code}: {issue.detail}")
            return [], outcome

        url = f"https://www.brvm.org/api/prices/{symbol}.csv?from={start_date.isoformat()}&to={end_date.isoformat()}"
        cached = self.raw_store.lookup(url)
        if cached:
            payload = Path(cached["payload_path"]).read_text(encoding="utf-8")
            records = parse_brvm_prices_csv(payload, symbol=symbol)
            outcome.records_seen = len(records)
            outcome.records_written = len(records)
            outcome.artifacts.append(cached)
            return records, outcome

        fetch_result = await self.http_client.fetch(url=url, source=self.source)
        metadata = self.raw_store.persist(
            source=self.source,
            fetch_result=fetch_result,
            parser_name=self.source.parser_name,
            classification=self.source.classification,
            confidence=self.source.trust_score,
        )
        outcome.artifacts.append(metadata)

        if not fetch_result.ok:
            message = f"BRVM fetch failed for {symbol}: {fetch_result.error_message or fetch_result.status_code}"
            outcome.add_error(message)
            self.gap_recorder.record(
                source_domain=self.source.domain,
                gap_type="price_gap",
                details=message,
                company_symbol=symbol,
                reference_url=url,
            )
            return [], outcome

        payload = fetch_result.body.decode("utf-8", errors="replace")
        records = parse_brvm_prices_csv(payload, symbol=symbol)

        valid_records: list[PriceRecord] = []
        for record in records:
            issues = validate_ohlcv(record)
            if issues:
                for issue in issues:
                    outcome.add_warning(f"{record.trade_date}: {issue.code}")
                continue
            valid_records.append(record)

        outcome.records_seen = len(records)
        outcome.records_written = len(valid_records)
        return valid_records, outcome

    async def collect_universe(self) -> tuple[list[UniverseEntry], IngestionOutcome]:
        outcome = IngestionOutcome(source_domain=self.source.domain, run_type="universe_backfill")
        url = "https://www.brvm.org/api/universe.csv"

        cached = self.raw_store.lookup(url)
        if cached:
            payload = Path(cached["payload_path"]).read_text(encoding="utf-8")
            entries = parse_universe_csv(payload)
            outcome.records_seen = len(entries)
            outcome.records_written = len(entries)
            outcome.artifacts.append(cached)
            return entries, outcome

        fetch_result = await self.http_client.fetch(url=url, source=self.source)
        metadata = self.raw_store.persist(
            source=self.source,
            fetch_result=fetch_result,
            parser_name="universe_csv_parser",
            classification=self.source.classification,
            confidence=self.source.trust_score,
        )
        outcome.artifacts.append(metadata)

        if not fetch_result.ok:
            message = f"BRVM universe fetch failed: {fetch_result.error_message or fetch_result.status_code}"
            outcome.add_error(message)
            return [], outcome

        entries = parse_universe_csv(fetch_result.body.decode("utf-8", errors="replace"))
        outcome.records_seen = len(entries)
        outcome.records_written = len(entries)
        return entries, outcome


class SikaFinanceCollector:
    def __init__(self, http_client: IngestionHTTPClient, raw_store: RawPayloadStore, gap_recorder: GapRecorder) -> None:
        self.http_client = http_client
        self.raw_store = raw_store
        self.gap_recorder = gap_recorder
        self.source = get_source("sikafinance.com")

    async def collect_prices(self, symbol: str) -> tuple[list[PriceRecord], IngestionOutcome]:
        outcome = IngestionOutcome(source_domain=self.source.domain, run_type="prices_backfill")
        url = f"https://www.sikafinance.com/marches/cours/{symbol}"

        cached = self.raw_store.lookup(url)
        if cached:
            payload = Path(cached["payload_path"]).read_text(encoding="utf-8")
            records = parse_sikafinance_prices_html(payload, symbol=symbol)
            outcome.records_seen = len(records)
            outcome.records_written = len(records)
            outcome.artifacts.append(cached)
            return records, outcome

        fetch_result = await self.http_client.fetch(url=url, source=self.source)
        metadata = self.raw_store.persist(
            source=self.source,
            fetch_result=fetch_result,
            parser_name=self.source.parser_name,
            classification=self.source.classification,
            confidence=self.source.trust_score,
        )
        outcome.artifacts.append(metadata)

        if not fetch_result.ok:
            message = f"SikaFinance fetch failed for {symbol}: {fetch_result.error_message or fetch_result.status_code}"
            outcome.add_error(message)
            self.gap_recorder.record(
                source_domain=self.source.domain,
                gap_type="price_gap",
                details=message,
                company_symbol=symbol,
                reference_url=url,
            )
            return [], outcome

        records = parse_sikafinance_prices_html(fetch_result.body.decode("utf-8", errors="replace"), symbol=symbol)
        outcome.records_seen = len(records)
        outcome.records_written = len(records)
        return records, outcome


class DocumentCollector:
    def __init__(self, http_client: IngestionHTTPClient, raw_store: RawPayloadStore, gap_recorder: GapRecorder) -> None:
        self.http_client = http_client
        self.raw_store = raw_store
        self.gap_recorder = gap_recorder

    async def discover_pdf_documents(
        self,
        *,
        source_domain: str,
        index_url: str,
        company_symbol: str | None,
        document_type: str,
    ) -> tuple[list[DocumentRecord], IngestionOutcome]:
        source = get_source(source_domain)
        outcome = IngestionOutcome(source_domain=source.domain, run_type="document_discovery")

        cached = self.raw_store.lookup(index_url)
        if cached:
            payload = Path(cached["payload_path"]).read_text(encoding="utf-8", errors="replace")
            documents = parse_document_links(
                payload,
                source_domain=source.domain,
                base_url=index_url,
                company_symbol=company_symbol,
                document_type=document_type,
            )
            outcome.records_seen = len(documents)
            outcome.records_written = len(documents)
            outcome.artifacts.append(cached)
            return documents, outcome

        fetch_result = await self.http_client.fetch(url=index_url, source=source)
        metadata = self.raw_store.persist(
            source=source,
            fetch_result=fetch_result,
            parser_name=source.parser_name,
            classification=source.classification,
            confidence=source.trust_score,
        )
        outcome.artifacts.append(metadata)

        if not fetch_result.ok:
            message = f"Document index fetch failed: {fetch_result.error_message or fetch_result.status_code}"
            outcome.add_error(message)
            self.gap_recorder.record(
                source_domain=source.domain,
                gap_type="document_missing",
                details=message,
                company_symbol=company_symbol,
                reference_url=index_url,
            )
            return [], outcome

        documents = parse_document_links(
            fetch_result.body.decode("utf-8", errors="replace"),
            source_domain=source.domain,
            base_url=index_url,
            company_symbol=company_symbol,
            document_type=document_type,
        )

        if not documents:
            self.gap_recorder.record(
                source_domain=source.domain,
                gap_type="document_missing",
                details="No PDF links discovered",
                company_symbol=company_symbol,
                reference_url=index_url,
            )

        outcome.records_seen = len(documents)
        outcome.records_written = len(documents)
        return documents, outcome


class RSSCollector:
    def __init__(self, http_client: IngestionHTTPClient, raw_store: RawPayloadStore) -> None:
        self.http_client = http_client
        self.raw_store = raw_store

    async def collect(self, source_domain: str, feed_url: str) -> tuple[list[DocumentRecord], IngestionOutcome]:
        source = get_source(source_domain)
        outcome = IngestionOutcome(source_domain=source.domain, run_type="rss_news")

        cached = self.raw_store.lookup(feed_url)
        if cached:
            payload = Path(cached["payload_path"]).read_text(encoding="utf-8", errors="replace")
            items = parse_rss_feed(payload, source_domain=source.domain)
            outcome.records_seen = len(items)
            outcome.records_written = len(items)
            outcome.artifacts.append(cached)
            return items, outcome

        fetch_result = await self.http_client.fetch(url=feed_url, source=source)
        metadata = self.raw_store.persist(
            source=source,
            fetch_result=fetch_result,
            parser_name=source.parser_name,
            classification=source.classification,
            confidence=source.trust_score,
        )
        outcome.artifacts.append(metadata)

        if not fetch_result.ok:
            outcome.add_error(f"RSS fetch failed: {fetch_result.error_message or fetch_result.status_code}")
            return [], outcome

        items = parse_rss_feed(fetch_result.body.decode("utf-8", errors="replace"), source_domain=source.domain)
        outcome.records_seen = len(items)
        outcome.records_written = len(items)
        return items, outcome


def discover_missing_document_candidates(
    *,
    search_payload: str,
    issuer_domains: set[str],
    source_domain: str,
    company_symbol: str,
) -> list[DocumentRecord]:
    hits = extract_candidate_urls(search_payload, issuer_domains=issuer_domains)
    documents: list[DocumentRecord] = []

    for hit in hits:
        documents.append(
            DocumentRecord(
                source_domain=source_domain,
                document_url=hit.url,
                title=hit.title,
                document_type="web_discovery",
                company_symbol=company_symbol,
                classification="official",
                confidence=0.65,
            )
        )

    logger.info("web_discovery_candidates", count=len(documents), company_symbol=company_symbol)
    return documents
