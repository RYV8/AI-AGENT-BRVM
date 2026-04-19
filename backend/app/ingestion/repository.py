from __future__ import annotations

from dataclasses import asdict
from datetime import date, datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    IngestionGap,
    IngestionRun,
    ListedCompany,
    MarketPriceDaily,
    RawHttpPayload,
    SourceDocument,
    SourceRegistry,
)
from app.ingestion.source_registry import list_sources
from app.ingestion.types import DocumentRecord, PriceRecord


async def _get_source(session: AsyncSession, source_domain: str) -> SourceRegistry:
    source = await session.scalar(select(SourceRegistry).where(SourceRegistry.domain == source_domain))
    if source is None:
        raise ValueError(f"Source not found in registry: {source_domain}")
    return source


async def sync_source_registry(session: AsyncSession) -> int:
    upserted = 0

    for source in list_sources(active_only=False):
        query = select(SourceRegistry).where(SourceRegistry.domain == source.domain)
        existing = await session.scalar(query)

        if existing is None:
            session.add(SourceRegistry(**asdict(source)))
            upserted += 1
            continue

        existing.display_name = source.display_name
        existing.tier = source.tier
        existing.source_type = source.source_type
        existing.parser_name = source.parser_name
        existing.priority = source.priority
        existing.enabled = source.enabled
        existing.verify_ssl = source.verify_ssl
        existing.rate_limit_per_minute = source.rate_limit_per_minute
        existing.min_delay_seconds = source.min_delay_seconds
        existing.max_retries = source.max_retries
        existing.backoff_factor = source.backoff_factor
        existing.classification = source.classification
        existing.trust_score = source.trust_score
        existing.notes = source.notes
        upserted += 1

    await session.commit()
    return upserted


async def start_ingestion_run(
    session: AsyncSession,
    *,
    source_domain: str,
    run_type: str,
    requested_from_date: date | None = None,
    requested_to_date: date | None = None,
    notes: str | None = None,
) -> IngestionRun:
    source = await _get_source(session, source_domain)
    run = IngestionRun(
        source_id=source.id,
        run_type=run_type,
        status="running",
        requested_from_date=requested_from_date,
        requested_to_date=requested_to_date,
        notes=notes,
    )
    session.add(run)
    await session.commit()
    await session.refresh(run)
    return run


async def finish_ingestion_run(
    session: AsyncSession,
    *,
    run_id: str,
    status: str,
    records_seen: int,
    records_written: int,
    errors_count: int,
    notes: str | None = None,
) -> None:
    run = await session.scalar(select(IngestionRun).where(IngestionRun.id == run_id))
    if run is None:
        raise ValueError(f"Ingestion run not found: {run_id}")

    run.status = status
    run.records_seen = records_seen
    run.records_written = records_written
    run.errors_count = errors_count
    run.ended_at = datetime.now(timezone.utc)
    if notes:
        run.notes = notes
    await session.commit()


async def store_raw_payload(
    session: AsyncSession,
    *,
    source_domain: str,
    metadata: dict,
    ingestion_run_id: str | None = None,
) -> RawHttpPayload:
    source = await _get_source(session, source_domain)

    existing = await session.scalar(
        select(RawHttpPayload).where(
            RawHttpPayload.request_url == metadata["request_url"],
            RawHttpPayload.payload_sha256 == metadata["payload_sha256"],
        )
    )
    if existing is not None:
        if existing.ingestion_run_id is None and ingestion_run_id is not None:
            existing.ingestion_run_id = ingestion_run_id
            await session.commit()
            await session.refresh(existing)
        return existing

    payload = RawHttpPayload(
        ingestion_run_id=ingestion_run_id,
        source_id=source.id,
        request_method="GET",
        request_url=metadata["request_url"],
        response_status=metadata.get("status_code"),
        response_headers=metadata.get("headers"),
        content_type=metadata.get("content_type"),
        content_length=metadata.get("content_length"),
        payload_sha256=metadata["payload_sha256"],
        payload_path=metadata["payload_path"],
        is_duplicate=metadata.get("is_duplicate", False),
        parser_name=metadata.get("parser_name", source.parser_name),
        source_classification=metadata.get("source_classification", source.classification),
        source_confidence=metadata.get("source_confidence", source.trust_score),
        ssl_verification_enabled=metadata.get("ssl_verification_enabled", source.verify_ssl),
        error_message=metadata.get("error_message"),
    )
    session.add(payload)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        payload = await session.scalar(
            select(RawHttpPayload).where(
                RawHttpPayload.request_url == metadata["request_url"],
                RawHttpPayload.payload_sha256 == metadata["payload_sha256"],
            )
        )
        if payload is None:
            raise
        return payload

    await session.refresh(payload)
    return payload


async def upsert_company_universe(
    session: AsyncSession,
    *,
    symbol: str,
    company_name: str,
    sector: str | None,
    source_domain: str,
) -> ListedCompany:
    existing = await session.scalar(select(ListedCompany).where(ListedCompany.symbol == symbol))
    if existing is None:
        company = ListedCompany(
            symbol=symbol,
            company_name=company_name,
            sector=sector,
            source_domain=source_domain,
        )
        session.add(company)
        await session.commit()
        await session.refresh(company)
        return company

    existing.company_name = company_name
    existing.sector = sector
    existing.source_domain = source_domain
    await session.commit()
    await session.refresh(existing)
    return existing


async def insert_market_prices(
    session: AsyncSession,
    *,
    source_domain: str,
    records: list[PriceRecord],
    source_payload_id: str | None,
) -> int:
    source = await _get_source(session, source_domain)

    inserted = 0
    for record in records:
        exists = await session.scalar(
            select(MarketPriceDaily).where(
                MarketPriceDaily.company_symbol == record.symbol,
                MarketPriceDaily.trade_date == record.trade_date,
                MarketPriceDaily.source_id == source.id,
            )
        )
        if exists is not None:
            continue

        session.add(
            MarketPriceDaily(
                company_symbol=record.symbol,
                trade_date=record.trade_date,
                open_price=record.open_price,
                high_price=record.high_price,
                low_price=record.low_price,
                close_price=record.close_price,
                volume=record.volume,
                value_traded=record.value_traded,
                source_id=source.id,
                source_payload_id=source_payload_id,
            )
        )
        inserted += 1

    await session.commit()
    return inserted


async def insert_documents(
    session: AsyncSession,
    *,
    records: list[DocumentRecord],
    source_domain: str,
    ingestion_run_id: str | None = None,
) -> int:
    source = await _get_source(session, source_domain)

    inserted = 0
    for record in records:
        existing = await session.scalar(
            select(SourceDocument).where(
                SourceDocument.document_url == record.document_url,
                SourceDocument.company_symbol == record.company_symbol,
            )
        )
        if existing is not None:
            continue

        session.add(
            SourceDocument(
                source_id=source.id,
                ingestion_run_id=ingestion_run_id,
                company_symbol=record.company_symbol,
                document_type=record.document_type,
                title=record.title,
                document_date=record.document_date,
                document_url=record.document_url,
                discovered_from_url=record.discovered_from_url,
                classification=record.classification,
                source_confidence=record.confidence,
                status="discovered",
            )
        )
        inserted += 1

    await session.commit()
    return inserted


async def insert_gap(
    session: AsyncSession,
    *,
    source_domain: str,
    gap_type: str,
    details: str,
    company_symbol: str | None = None,
    gap_year: int | None = None,
    reference_url: str | None = None,
    status: str = "open",
) -> IngestionGap:
    source = await _get_source(session, source_domain)
    gap = IngestionGap(
        source_id=source.id,
        company_symbol=company_symbol,
        gap_type=gap_type,
        gap_year=gap_year,
        reference_url=reference_url,
        details=details,
        status=status,
    )
    session.add(gap)
    await session.commit()
    await session.refresh(gap)
    return gap
