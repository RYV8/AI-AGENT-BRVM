from __future__ import annotations

import asyncio
import json
import re
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Any

from app.core.logging import get_logger
from app.db.session import get_session_factory
from app.ingestion.collectors import BRVMCollector, DocumentCollector, RSSCollector, RichBourseCollector, SikaFinanceCollector
from app.ingestion.foundational import COMPANY_ALIAS_OVERRIDES, build_company_alias_records, normalize_alias_value
from app.ingestion.gaps import GapRecorder, build_gap_report
from app.ingestion.http import IngestionHTTPClient
from app.ingestion.parsers import UniverseEntry
from app.ingestion.raw_store import RawPayloadStore
from app.ingestion.source_profiles import get_company_source_profile
from app.ingestion.repository import (
    finish_ingestion_run,
    insert_documents,
    insert_gap,
    insert_market_prices,
    resolve_gaps,
    start_ingestion_run,
    store_raw_payloads,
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
    UniverseEntry("SDCC", "Sodeci"),
    UniverseEntry("SDSC", "Africa Global Logistics CI"),
    UniverseEntry("SGBC", "Societe Generale CI"),
    UniverseEntry("SHEC", "Shell CI"),
    UniverseEntry("SIBC", "SIB CI"),
    UniverseEntry("SNTS", "Sonatel"),
    UniverseEntry("SPHC", "SAPH"),
    UniverseEntry("STBC", "Sitab"),
    UniverseEntry("TTLC", "TotalEnergies CI"),
)


_MVP_COMPANY_NAMES = {entry.symbol: entry.company_name for entry in MVP_UNIVERSE_FALLBACK}


def _company_aliases(symbol: str) -> set[str]:
    company_name = _MVP_COMPANY_NAMES.get(symbol, symbol)
    alias_records = build_company_alias_records(
        symbol,
        company_name,
        source_domain='backfill_filter',
        extra_aliases=COMPANY_ALIAS_OVERRIDES.get(symbol, ()),
    )
    return {record.normalized_value for record in alias_records if record.normalized_value}


def _extract_years_from_text(value: str | None) -> set[int]:
    if not value:
        return set()
    return {int(token) for token in re.findall(r"(?:19|20)\d{2}", value)}


def _document_candidate_years(document: DocumentRecord) -> set[int]:
    title_years = _extract_years_from_text(document.title)
    if title_years:
        return title_years

    years = set()
    if document.document_date is not None:
        years.add(document.document_date.year)
    years.update(_extract_years_from_text(document.document_url))
    years.update(_extract_years_from_text(document.discovered_from_url))
    return years


def _document_identity(document: DocumentRecord) -> tuple[str | None, str, str, str]:
    return (
        document.company_symbol,
        document.document_url,
        document.document_type,
        normalize_alias_value(document.title),
    )


def _document_matches_company(
    document: DocumentRecord,
    symbol: str,
    *,
    trust_assigned_symbol: bool = True,
    include_discovered_from_url: bool = True,
) -> bool:
    if trust_assigned_symbol and document.company_symbol is not None:
        return document.company_symbol == symbol

    haystacks = [document.title, document.document_url]
    if include_discovered_from_url:
        haystacks.append(document.discovered_from_url)

    normalized_haystacks = [normalize_alias_value(value) for value in haystacks if value]
    if not normalized_haystacks:
        return False

    aliases = _company_aliases(symbol)
    return any(alias and alias in haystack for alias in aliases for haystack in normalized_haystacks)


def _matches_africabourse_anchor_fallback(
    record: DocumentRecord,
    *,
    anchor_dates: set[date] | None,
) -> bool:
    if record.source_domain != 'africabourse.com':
        return False
    if record.document_type not in {'secondary_dividend_notice', 'secondary_financial_notice'}:
        return False
    if record.document_date is None or not anchor_dates:
        return False
    return any(abs((record.document_date - anchor_date).days) <= 1 for anchor_date in anchor_dates)


def _filter_documents_for_year(
    records: list[DocumentRecord],
    year: int,
    *,
    anchor_dates: set[date] | None = None,
) -> list[DocumentRecord]:
    filtered: list[DocumentRecord] = []
    seen_documents: set[tuple[str | None, str, str, str]] = set()
    for record in records:
        candidate_years = _document_candidate_years(record)
        if year not in candidate_years and not _matches_africabourse_anchor_fallback(record, anchor_dates=anchor_dates):
            continue
        identity = _document_identity(record)
        if identity in seen_documents:
            continue
        seen_documents.add(identity)
        filtered.append(record)
    return filtered


def _filter_documents_for_company(
    records: list[DocumentRecord],
    symbol: str,
    *,
    trust_assigned_symbol: bool = True,
    include_discovered_from_url: bool = True,
) -> list[DocumentRecord]:
    filtered: list[DocumentRecord] = []
    seen_documents: set[tuple[str | None, str, str, str]] = set()
    for record in records:
        if not _document_matches_company(
            record,
            symbol,
            trust_assigned_symbol=trust_assigned_symbol,
            include_discovered_from_url=include_discovered_from_url,
        ):
            continue
        candidate = DocumentRecord(
            source_domain=record.source_domain,
            document_url=record.document_url,
            title=record.title,
            document_type=record.document_type,
            company_symbol=symbol,
            document_date=record.document_date,
            discovered_from_url=record.discovered_from_url,
            classification=record.classification,
            confidence=record.confidence,
            mime_type=record.mime_type,
        )
        identity = _document_identity(candidate)
        if identity in seen_documents:
            continue
        seen_documents.add(identity)
        filtered.append(candidate)
    return filtered


def _normalize_candidate_url(url: str) -> str:
    candidate = url.strip()
    if candidate.startswith("http://") or candidate.startswith("https://"):
        return candidate
    return f"https://{candidate.lstrip('/')}"


def _static_document_candidates(symbol: str, issuer_domain_map: dict[str, str]) -> list[tuple[str, str, str]]:
    profile = get_company_source_profile(symbol)
    candidates: list[tuple[str, str, str]] = []

    for url in (profile.investor_relations_url, profile.website_url, *profile.extra_document_urls):
        if url:
            candidates.append(("emitteurs", url, "issuer_site_publication"))

    richbourse_symbol = profile.richbourse_symbol or symbol
    candidates.append(
        (
            "richbourse.com",
            f"https://www.richbourse.com/common/actualite/index/{richbourse_symbol}",
            "secondary_publication_notice",
        )
    )
    candidates.append(
        (
            'africabourse.com',
            'https://www.africabourse.com/bulletins-officiels-de-la-cote',
            'secondary_bulletin',
        )
    )
    for pubid in (1, 2, 3, 4, 5):
        candidates.append(
            (
                'africabourse.com',
                f'https://www.africabourse.com/nos_publication/?pubid={pubid}&locale=fr',
                'secondary_publication',
            )
        )

    legacy_domain = issuer_domain_map.get(symbol)
    if legacy_domain:
        candidates.append(("emitteurs", _normalize_candidate_url(legacy_domain), "issuer_site_publication"))

    deduped: list[tuple[str, str, str]] = []
    seen: set[tuple[str, str]] = set()
    for source_domain, index_url, document_type in candidates:
        key = (source_domain, index_url)
        if key in seen:
            continue
        seen.add(key)
        deduped.append((source_domain, index_url, document_type))
    return deduped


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
    return await store_raw_payloads(
        session,
        source_domain=outcome.source_domain,
        artifacts=outcome.artifacts,
        ingestion_run_id=run_id,
    )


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
            profile = get_company_source_profile(entry.symbol)
            await upsert_company_universe(
                session,
                symbol=entry.symbol,
                company_name=entry.company_name,
                sector=entry.sector,
                source_domain=outcome.source_domain,
                website_url=profile.website_url,
                investor_relations_url=profile.investor_relations_url,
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

        if entries:
            await resolve_gaps(
                session,
                source_domain=outcome.source_domain,
                gap_type='universe_gap',
                reference_url='https://www.brvm.org/api/universe.csv',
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
                commit=False,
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
        _write_jsonl(
            target,
            [
                {
                    **asdict(entry),
                    "website_url": profile.website_url,
                    "investor_relations_url": profile.investor_relations_url,
                    "sika_market_code": profile.sika_market_code,
                    "richbourse_symbol": profile.richbourse_symbol,
                }
                for entry in entries
                for profile in [get_company_source_profile(entry.symbol)]
            ],
        )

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


async def run_price_backfill_10y(
    raw_storage_path: str,
    symbols: list[str],
    end_date: date | None = None,
    max_parallel_symbols: int = 4,
) -> dict[str, Any]:
    today = end_date or date.today()
    start = date(today.year - 10, 1, 1)

    http_client = IngestionHTTPClient()
    raw_store = RawPayloadStore(raw_storage_path)
    gap_recorder = GapRecorder(Path(raw_storage_path) / "gaps" / "gaps.jsonl")

    richbourse = RichBourseCollector(
        http_client=http_client,
        raw_store=raw_store,
        gap_recorder=gap_recorder,
        page_batch_size=12,
    )
    sika = SikaFinanceCollector(http_client=http_client, raw_store=raw_store, gap_recorder=gap_recorder)
    brvm = BRVMCollector(http_client=http_client, raw_store=raw_store, gap_recorder=gap_recorder)

    symbol_semaphore = asyncio.Semaphore(max(1, max_parallel_symbols))
    db_write_lock = asyncio.Lock()

    async def _persist_stage(
        *,
        db_session,
        symbol: str,
        records: list[PriceRecord],
        outcome,
    ) -> int:
        if db_session is None:
            return 0

        async with db_write_lock:
            result = await _persist_price_run(
                db_session,
                symbol=symbol,
                start_date=start,
                end_date=today,
                records=records,
                outcome=outcome,
            )
        return int(result["db_records_written"])

    async def _backfill_symbol(symbol: str, db_session) -> dict[str, Any]:
        async with symbol_semaphore:
            profile = get_company_source_profile(symbol)
            richbourse_symbol = profile.richbourse_symbol or symbol
            sika_market_code = profile.sika_market_code or symbol

            records: list[PriceRecord] = []
            richbourse_outcome = None
            sika_outcome = None
            brvm_outcome = None
            db_records_written = 0

            try:
                records, richbourse_outcome = await richbourse.collect_prices(
                    path_symbol=richbourse_symbol,
                    company_symbol=symbol,
                    start_date=start,
                    end_date=today,
                )
                db_records_written += await _persist_stage(
                    db_session=db_session,
                    symbol=symbol,
                    records=records,
                    outcome=richbourse_outcome,
                )

                if not records:
                    records, sika_outcome = await sika.collect_prices(company_symbol=symbol, market_code=sika_market_code)
                    records = [record for record in records if start <= record.trade_date <= today]
                    sika_outcome.records_written = len(records)
                    db_records_written += await _persist_stage(
                        db_session=db_session,
                        symbol=symbol,
                        records=records,
                        outcome=sika_outcome,
                    )

                    if not records:
                        records, brvm_outcome = await brvm.collect_prices(symbol=symbol, start_date=start, end_date=today)
                        db_records_written += await _persist_stage(
                            db_session=db_session,
                            symbol=symbol,
                            records=records,
                            outcome=brvm_outcome,
                        )

                        if not records:
                            logger.warning(
                                "prices_backfill_symbol_failed",
                                symbol=symbol,
                                brvm_errors=brvm_outcome.errors if brvm_outcome is not None else [],
                                richbourse_errors=richbourse_outcome.errors if richbourse_outcome is not None else [],
                                sika_errors=sika_outcome.errors if sika_outcome is not None else [],
                            )
                            return {
                                "symbol": symbol,
                                "records_written": 0,
                                "db_records_written": db_records_written,
                                "failed": True,
                            }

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
                return {
                    "symbol": symbol,
                    "records_written": len(records),
                    "db_records_written": db_records_written,
                    "failed": False,
                }
            except Exception as exc:
                logger.warning("prices_backfill_symbol_unhandled_error", symbol=symbol, error=str(exc))
                return {
                    "symbol": symbol,
                    "records_written": 0,
                    "db_records_written": db_records_written,
                    "failed": True,
                }

    async with _optional_db_session() as db_session:
        results = await asyncio.gather(*(_backfill_symbol(symbol, db_session) for symbol in symbols))

    total_written = 0
    failures: list[str] = []
    db_records_written = 0
    for result in results:
        total_written += int(result["records_written"])
        db_records_written += int(result["db_records_written"])
        if result["failed"]:
            failures.append(result["symbol"])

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
            static_candidates = _static_document_candidates(symbol, issuer_domain_map)
            for year in years:
                docs_for_pair = 0
                anchor_dates: set[date] = set()
                year_candidates = [
                    (
                        "brvm.org",
                        f"https://www.brvm.org/fr/emetteurs/{symbol}?year={year}",
                        "issuer_publication",
                    ),
                    (
                        "amf-umoa.org",
                        f"https://www.amf-umoa.org/publications?issuer={symbol}&year={year}",
                        "regulator_publication",
                    ),
                    *static_candidates,
                ]

                for source_domain, index_url, document_type in year_candidates:
                    docs, outcome = await collector.discover_pdf_documents(
                        source_domain=source_domain,
                        index_url=index_url,
                        company_symbol=symbol,
                        document_type=document_type,
                        target_year=year,
                        anchor_dates=anchor_dates if source_domain == 'africabourse.com' else None,
                    )
                    if source_domain in {'africabourse.com', 'richbourse.com'}:
                        docs = _filter_documents_for_company(
                            docs,
                            symbol,
                            trust_assigned_symbol=False,
                            include_discovered_from_url=False,
                        )
                    filtered_docs = _filter_documents_for_year(docs, year, anchor_dates=anchor_dates if source_domain == 'africabourse.com' else None)
                    outcome.records_written = len(filtered_docs)

                    all_docs.extend(filtered_docs)
                    docs_for_pair += len(filtered_docs)
                    if source_domain != 'africabourse.com':
                        anchor_dates.update(doc.document_date for doc in filtered_docs if doc.document_date is not None)
                    result = await _persist_document_run(
                        db_session,
                        symbol=symbol,
                        year=year,
                        records=filtered_docs,
                        outcome=outcome,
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

    deduped_docs: list[DocumentRecord] = []
    seen_documents: set[tuple[str | None, str, str, str]] = set()
    for doc in all_docs:
        identity = _document_identity(doc)
        if identity in seen_documents:
            continue
        seen_documents.add(identity)
        deduped_docs.append(doc)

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
                "mime_type": doc.mime_type,
            }
            for doc in deduped_docs
        ],
    )

    summary = {
        "symbols_requested": len(symbols),
        "years_requested": years,
        "documents_discovered": len(deduped_docs),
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
