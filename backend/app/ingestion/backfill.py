from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Any

from app.core.logging import get_logger
from app.db.session import get_session_factory
from app.ingestion.collectors import BRVMCollector, DocumentCollector, RSSCollector, SikaFinanceCollector
from app.ingestion.gaps import GapRecorder, build_gap_report
from app.ingestion.http import IngestionHTTPClient
from app.ingestion.parsers import UniverseEntry
from app.ingestion.raw_store import RawPayloadStore
from app.ingestion.repository import (
    finish_ingestion_run,
    insert_documents,
    insert_gap,
    insert_market_prices,
    start_ingestion_run,
    store_raw_payload,
    sync_source_registry,
    upsert_company_universe,
)
from app.ingestion.types import DocumentRecord, PriceRecord

logger = get_logger(__name__)

MVP_UNIVERSE_FALLBACK: tuple[UniverseEntry, ...] = (
    UniverseEntry("BICC", "BICICI"),
    UniverseEntry("BOAB", "BOA Benin"),
    UniverseEntry("BOAC", "BOA Cote d'Ivoire"),
    UniverseEntry("BOAN", "BOA Niger"),
    UniverseEntry("CFAC", "CFAO Motors CI"),
    UniverseEntry("CIEC", "CIE"),
    UniverseEntry("ETIT", "Ecobank Transnational"),
    UniverseEntry("NSBC", "NSIA Banque CI"),
    UniverseEntry("ONTC", "ONATEL Burkina Faso"),
    UniverseEntry("ORAC", "Orange CI"),
    UniverseEntry("PALC", "Palm CI"),
    UniverseEntry("SAFC", "Safca"),
    UniverseEntry("SDSC", "Sodeci"),
    UniverseEntry("SGBC", "Societe Generale CI"),
    UniverseEntry("SHEC", "Shell CI"),
    UniverseEntry("SIBC", "SIB CI"),
    UniverseEntry("SNTS", "Sonatel"),
    UniverseEntry("SPHC", "SAPH"),
    UniverseEntry("STBC", "Sitab"),
    UniverseEntry("TTLC", "TotalEnergies CI"),
)


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    _ensure_parent(path)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _compose_notes(errors: list[str], warnings: list[str]) -> str | None:
    items = [*errors, *warnings]
    if not items:
        return None
    return " | ".join(items[:20])


def _refresh_gap_report(raw_storage_path: str) -> dict[str, Any]:
    gap_file = Path(raw_storage_path) / "gaps" / "gaps.jsonl"
    report_file = Path(raw_storage_path) / "gaps" / "gaps_by_company_year.json"
    report = build_gap_report(gap_file, report_file)
    return {
        "gap_report_path": str(report_file),
        "gap_groups": report["total_groups"],
    }


@asynccontextmanager
async def _optional_db_session():
    session_cm = None
    try:
        factory = get_session_factory()
        session_cm = factory()
        session = await session_cm.__aenter__()
        await sync_source_registry(session)
    except Exception as exc:
        if session_cm is not None:
            await session_cm.__aexit__(None, None, None)
        logger.warning("ingestion_db_unavailable", error=str(exc))
        yield None
        return

    try:
        yield session
    finally:
        if session_cm is not None:
            await session_cm.__aexit__(None, None, None)


async def _persist_artifacts(session, *, outcome, run_id: str) -> list[str]:
    payload_ids: list[str] = []
    for artifact in outcome.artifacts:
        payload = await store_raw_payload(
            session,
            source_domain=outcome.source_domain,
            metadata=artifact,
            ingestion_run_id=run_id,
        )
        payload_ids.append(payload.id)
    return payload_ids


async def _persist_universe_run(session, *, entries: list[UniverseEntry], outcome) -> dict[str, Any]:
    if session is None:
        return {"db_records_written": 0, "ingestion_run_id": None}

    try:
        run = await start_ingestion_run(
            session,
            source_domain=outcome.source_domain,
            run_type=outcome.run_type,
        )
        await _persist_artifacts(session, outcome=outcome, run_id=run.id)

        db_written = 0
        for entry in entries:
            await upsert_company_universe(
                session,
                symbol=entry.symbol,
                company_name=entry.company_name,
                sector=entry.sector,
                source_domain=outcome.source_domain,
            )
            db_written += 1

        for err in outcome.errors:
            await insert_gap(
                session,
                source_domain=outcome.source_domain,
                gap_type="universe_gap",
                details=err,
                reference_url="https://www.brvm.org/api/universe.csv",
            )

        await finish_ingestion_run(
            session,
            run_id=run.id,
            status="failed" if outcome.errors and db_written == 0 else "completed",
            records_seen=outcome.records_seen,
            records_written=db_written,
            errors_count=len(outcome.errors),
            notes=_compose_notes(outcome.errors, outcome.warnings),
        )
        return {"db_records_written": db_written, "ingestion_run_id": run.id}
    except Exception as exc:
        logger.warning("ingestion_db_persist_failed", run_type=outcome.run_type, source=outcome.source_domain, error=str(exc))
        return {"db_records_written": 0, "ingestion_run_id": None}


async def _persist_price_run(
    session,
    *,
    symbol: str,
    start_date: date,
    end_date: date,
    records: list[PriceRecord],
    outcome,
) -> dict[str, Any]:
    if session is None:
        return {"db_records_written": 0, "ingestion_run_id": None}

    try:
        run = await start_ingestion_run(
            session,
            source_domain=outcome.source_domain,
            run_type=outcome.run_type,
            requested_from_date=start_date,
            requested_to_date=end_date,
            notes=f"symbol={symbol}",
        )
        payload_ids = await _persist_artifacts(session, outcome=outcome, run_id=run.id)

        db_written = 0
        if records:
            db_written = await insert_market_prices(
                session,
                source_domain=outcome.source_domain,
                records=records,
                source_payload_id=payload_ids[-1] if payload_ids else None,
            )

        for err in outcome.errors:
            await insert_gap(
                session,
                source_domain=outcome.source_domain,
                gap_type="price_gap",
                details=err,
                company_symbol=symbol,
            )

        await finish_ingestion_run(
            session,
            run_id=run.id,
            status="failed" if outcome.errors and db_written == 0 else "completed",
            records_seen=outcome.records_seen,
            records_written=db_written,
            errors_count=len(outcome.errors),
            notes=_compose_notes(outcome.errors, outcome.warnings),
        )
        return {"db_records_written": db_written, "ingestion_run_id": run.id}
    except Exception as exc:
        logger.warning(
            "ingestion_db_persist_failed",
            run_type=outcome.run_type,
            source=outcome.source_domain,
            symbol=symbol,
            error=str(exc),
        )
        return {"db_records_written": 0, "ingestion_run_id": None}


async def _persist_document_run(
    session,
    *,
    symbol: str,
    year: int,
    records: list[DocumentRecord],
    outcome,
) -> dict[str, Any]:
    if session is None:
        return {"db_records_written": 0, "ingestion_run_id": None}

    try:
        run = await start_ingestion_run(
            session,
            source_domain=outcome.source_domain,
            run_type=outcome.run_type,
            requested_from_date=date(year, 1, 1),
            requested_to_date=date(year, 12, 31),
            notes=f"symbol={symbol};year={year}",
        )
        await _persist_artifacts(session, outcome=outcome, run_id=run.id)

        db_written = await insert_documents(
            session,
            records=records,
            source_domain=outcome.source_domain,
            ingestion_run_id=run.id,
        )

        for err in outcome.errors:
            await insert_gap(
                session,
                source_domain=outcome.source_domain,
                gap_type="document_missing",
                details=err,
                company_symbol=symbol,
                gap_year=year,
            )

        await finish_ingestion_run(
            session,
            run_id=run.id,
            status="failed" if outcome.errors and db_written == 0 else "completed",
            records_seen=outcome.records_seen,
            records_written=db_written,
            errors_count=len(outcome.errors),
            notes=_compose_notes(outcome.errors, outcome.warnings),
        )
        return {"db_records_written": db_written, "ingestion_run_id": run.id}
    except Exception as exc:
        logger.warning(
            "ingestion_db_persist_failed",
            run_type=outcome.run_type,
            source=outcome.source_domain,
            symbol=symbol,
            year=year,
            error=str(exc),
        )
        return {"db_records_written": 0, "ingestion_run_id": None}


async def run_universe_backfill(raw_storage_path: str) -> dict[str, Any]:
    http_client = IngestionHTTPClient()
    raw_store = RawPayloadStore(raw_storage_path)
    gap_recorder = GapRecorder(Path(raw_storage_path) / "gaps" / "gaps.jsonl")
    brvm = BRVMCollector(http_client=http_client, raw_store=raw_store, gap_recorder=gap_recorder)

    async with _optional_db_session() as db_session:
        entries, outcome = await brvm.collect_universe()
        if not entries:
            entries = list(MVP_UNIVERSE_FALLBACK)
            outcome.add_warning("Fallback universe used because BRVM universe endpoint failed")

        target = Path(raw_storage_path) / "normalized" / "universe_mvp.jsonl"
        _write_jsonl(target, [asdict(entry) for entry in entries])

        db_summary = await _persist_universe_run(db_session, entries=entries, outcome=outcome)

    summary = {
        "source": outcome.source_domain,
        "records_written": len(entries),
        "warnings": outcome.warnings,
        "errors": outcome.errors,
        **db_summary,
        **_refresh_gap_report(raw_storage_path),
    }
    logger.info("universe_backfill_completed", **summary)
    return summary


async def run_price_backfill_10y(raw_storage_path: str, symbols: list[str], end_date: date | None = None) -> dict[str, Any]:
    today = end_date or date.today()
    start = date(today.year - 10, 1, 1)

    http_client = IngestionHTTPClient()
    raw_store = RawPayloadStore(raw_storage_path)
    gap_recorder = GapRecorder(Path(raw_storage_path) / "gaps" / "gaps.jsonl")

    brvm = BRVMCollector(http_client=http_client, raw_store=raw_store, gap_recorder=gap_recorder)
    sika = SikaFinanceCollector(http_client=http_client, raw_store=raw_store, gap_recorder=gap_recorder)

    total_written = 0
    failures: list[str] = []
    db_records_written = 0

    async with _optional_db_session() as db_session:
        for symbol in symbols:
            records, brvm_outcome = await brvm.collect_prices(symbol=symbol, start_date=start, end_date=today)
            brvm_db = await _persist_price_run(
                db_session,
                symbol=symbol,
                start_date=start,
                end_date=today,
                records=records,
                outcome=brvm_outcome,
            )
            db_records_written += int(brvm_db["db_records_written"])

            if not records:
                records, sika_outcome = await sika.collect_prices(symbol=symbol)
                sika_db = await _persist_price_run(
                    db_session,
                    symbol=symbol,
                    start_date=start,
                    end_date=today,
                    records=records,
                    outcome=sika_outcome,
                )
                db_records_written += int(sika_db["db_records_written"])

                if not records:
                    failures.append(symbol)
                    logger.warning(
                        "prices_backfill_symbol_failed",
                        symbol=symbol,
                        brvm_errors=brvm_outcome.errors,
                        sika_errors=sika_outcome.errors,
                    )
                    continue

            target = Path(raw_storage_path) / "normalized" / "prices" / f"{symbol}.jsonl"
            _write_jsonl(
                target,
                [
                    {
                        "symbol": record.symbol,
                        "trade_date": record.trade_date.isoformat(),
                        "open": str(record.open_price),
                        "high": str(record.high_price),
                        "low": str(record.low_price),
                        "close": str(record.close_price),
                        "volume": record.volume,
                        "value_traded": str(record.value_traded) if record.value_traded is not None else None,
                        "source_domain": record.source_domain,
                    }
                    for record in records
                ],
            )
            total_written += len(records)

    summary = {
        "symbols_requested": len(symbols),
        "symbols_failed": failures,
        "records_written": total_written,
        "db_records_written": db_records_written,
        "start_date": start.isoformat(),
        "end_date": today.isoformat(),
        **_refresh_gap_report(raw_storage_path),
    }
    logger.info("price_backfill_completed", **summary)
    return summary


async def run_document_backfill(
    raw_storage_path: str,
    symbols: list[str],
    years: list[int],
    issuer_domain_map: dict[str, str] | None = None,
) -> dict[str, Any]:
    issuer_domain_map = issuer_domain_map or {}

    http_client = IngestionHTTPClient()
    raw_store = RawPayloadStore(raw_storage_path)
    gap_recorder = GapRecorder(Path(raw_storage_path) / "gaps" / "gaps.jsonl")
    collector = DocumentCollector(http_client=http_client, raw_store=raw_store, gap_recorder=gap_recorder)

    all_docs: list[DocumentRecord] = []
    db_records_written = 0

    async with _optional_db_session() as db_session:
        for symbol in symbols:
            issuer_domain = issuer_domain_map.get(symbol)
            for year in years:
                docs_for_pair = 0

                brvm_url = f"https://www.brvm.org/fr/emetteurs/{symbol}?year={year}"
                docs, brvm_outcome = await collector.discover_pdf_documents(
                    source_domain="brvm.org",
                    index_url=brvm_url,
                    company_symbol=symbol,
                    document_type="issuer_publication",
                )
                all_docs.extend(docs)
                docs_for_pair += len(docs)
                result = await _persist_document_run(
                    db_session,
                    symbol=symbol,
                    year=year,
                    records=docs,
                    outcome=brvm_outcome,
                )
                db_records_written += int(result["db_records_written"])

                amf_url = f"https://www.amf-umoa.org/publications?issuer={symbol}&year={year}"
                amf_docs, amf_outcome = await collector.discover_pdf_documents(
                    source_domain="amf-umoa.org",
                    index_url=amf_url,
                    company_symbol=symbol,
                    document_type="regulator_publication",
                )
                all_docs.extend(amf_docs)
                docs_for_pair += len(amf_docs)
                result = await _persist_document_run(
                    db_session,
                    symbol=symbol,
                    year=year,
                    records=amf_docs,
                    outcome=amf_outcome,
                )
                db_records_written += int(result["db_records_written"])

                if issuer_domain:
                    issuer_url = f"https://{issuer_domain}/investisseurs?year={year}"
                    issuer_docs, issuer_outcome = await collector.discover_pdf_documents(
                        source_domain="emitteurs",
                        index_url=issuer_url,
                        company_symbol=symbol,
                        document_type="issuer_site_publication",
                    )
                    all_docs.extend(issuer_docs)
                    docs_for_pair += len(issuer_docs)
                    result = await _persist_document_run(
                        db_session,
                        symbol=symbol,
                        year=year,
                        records=issuer_docs,
                        outcome=issuer_outcome,
                    )
                    db_records_written += int(result["db_records_written"])

                if docs_for_pair == 0:
                    message = f"No documents discovered for {symbol} in {year}"
                    gap_recorder.record(
                        source_domain="brvm.org",
                        gap_type="document_missing",
                        details=message,
                        company_symbol=symbol,
                        gap_year=year,
                    )
                    if db_session is not None:
                        await insert_gap(
                            db_session,
                            source_domain="brvm.org",
                            gap_type="document_missing",
                            details=message,
                            company_symbol=symbol,
                            gap_year=year,
                        )

    target = Path(raw_storage_path) / "normalized" / "documents" / "documents.jsonl"
    _write_jsonl(
        target,
        [
            {
                "source_domain": doc.source_domain,
                "document_url": doc.document_url,
                "title": doc.title,
                "document_type": doc.document_type,
                "company_symbol": doc.company_symbol,
                "document_date": doc.document_date.isoformat() if doc.document_date else None,
                "discovered_from_url": doc.discovered_from_url,
                "classification": doc.classification,
                "confidence": doc.confidence,
            }
            for doc in all_docs
        ],
    )

    summary = {
        "symbols_requested": len(symbols),
        "years_requested": years,
        "documents_discovered": len(all_docs),
        "db_records_written": db_records_written,
        **_refresh_gap_report(raw_storage_path),
    }
    logger.info("document_backfill_completed", **summary)
    return summary


async def run_optional_rss_capture(raw_storage_path: str) -> dict[str, Any]:
    http_client = IngestionHTTPClient()
    raw_store = RawPayloadStore(raw_storage_path)
    collector = RSSCollector(http_client=http_client, raw_store=raw_store)

    feeds = {
        "jeuneafrique.com": "https://www.jeuneafrique.com/feed/",
        "apanews.net": "https://apanews.net/feed/",
    }

    total_items = 0
    failures: list[str] = []

    for source_domain, feed_url in feeds.items():
        items, outcome = await collector.collect(source_domain=source_domain, feed_url=feed_url)
        if outcome.errors:
            failures.append(source_domain)
        total_items += len(items)

    summary = {
        "feeds": len(feeds),
        "items_collected": total_items,
        "feeds_failed": failures,
    }
    logger.info("rss_capture_completed", **summary)
    return summary


def run(coro):
    return asyncio.run(coro)
