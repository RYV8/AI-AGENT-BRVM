from __future__ import annotations

from dataclasses import asdict
from datetime import date, datetime, timezone
from urllib.parse import urlparse
from uuid import uuid4

from sqlalchemy import delete, insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    CompanyAlias,
    Dividend,
    FinancialPeriod,
    FinancialStatementLine,
    IngestionGap,
    IngestionRun,
    ListedCompany,
    MarketPriceDaily,
    RawHttpPayload,
    SourceDocument,
    SourceRegistry,
)
from app.ingestion.source_registry import list_sources
from app.ingestion.types import (
    AliasRecord,
    DividendRecord,
    DocumentRecord,
    FinancialPeriodRecord,
    FinancialStatementLineRecord,
    PriceRecord,
)


async def _get_source(session: AsyncSession, source_domain: str) -> SourceRegistry:
    cache = session.info.setdefault('source_registry_cache', {})
    source = cache.get(source_domain)
    if source is not None:
        return source

    source = await session.scalar(select(SourceRegistry).where(SourceRegistry.domain == source_domain))
    if source is None:
        raise ValueError(f'Source not found in registry: {source_domain}')

    cache[source_domain] = source
    return source


def _apply_updates(instance: object, values: dict[str, object]) -> bool:
    changed = False
    for field_name, value in values.items():
        if getattr(instance, field_name) != value:
            setattr(instance, field_name, value)
            changed = True
    return changed


def _document_title_from_url(document_url: str, fallback: str) -> str:
    path = urlparse(document_url).path.rstrip('/')
    name = path.rsplit('/', 1)[-1] if path else ''
    return name or fallback


def _dividend_event_keys(
    *,
    dividend_type: str,
    ex_date: date | None,
    payment_date: date | None,
    declaration_date: date | None,
    record_date: date | None,
    dividend_per_share,
    gross_amount_total,
    currency: str,
) -> set[tuple[object, ...]]:
    keys: set[tuple[object, ...]] = {('dividend_type', dividend_type), ('currency', currency)}

    for value in (ex_date, payment_date, declaration_date, record_date):
        if value is not None:
            keys.add(('date', value))

    if dividend_per_share is not None:
        keys.add(('dividend_per_share', dividend_per_share, currency))
    if gross_amount_total is not None:
        keys.add(('gross_amount_total', gross_amount_total, currency))

    return keys


def _dividend_event_matches(existing: Dividend, record: DividendRecord) -> bool:
    if existing.company_symbol != record.company_symbol:
        return False
    if existing.fiscal_year != record.fiscal_year:
        return False
    if existing.dividend_type != record.dividend_type:
        return False

    date_pairs = (
        (existing.ex_date, record.ex_date),
        (existing.payment_date, record.payment_date),
        (existing.declaration_date, record.declaration_date),
        (existing.record_date, record.record_date),
    )
    for existing_value, record_value in date_pairs:
        if existing_value is not None and record_value is not None and existing_value == record_value:
            return True

    monetary_pairs = (
        (existing.dividend_per_share, record.dividend_per_share),
        (existing.gross_amount_total, record.gross_amount_total),
    )
    for existing_value, record_value in monetary_pairs:
        if existing_value is not None and record_value is not None and existing_value == record_value:
            return True

    return False


async def _resolve_or_create_source_document(
    session: AsyncSession,
    *,
    source_domain: str,
    company_symbol: str,
    source_document_id: str | None,
    source_document_url: str | None,
    source_document_title: str | None,
    source_document_date: date | None,
    document_type: str,
) -> SourceDocument | None:
    if source_document_id:
        document = await session.scalar(select(SourceDocument).where(SourceDocument.id == source_document_id))
        if document is None:
            raise ValueError(f'Source document not found: {source_document_id}')
        return document

    if not source_document_url:
        return None

    document = await session.scalar(select(SourceDocument).where(SourceDocument.document_url == source_document_url))
    if document is not None:
        updates = {}
        if document.company_symbol is None and company_symbol:
            updates['company_symbol'] = company_symbol
        if document.document_date is None and source_document_date is not None:
            updates['document_date'] = source_document_date
        if source_document_title and document.title != source_document_title:
            updates['title'] = source_document_title
        if updates:
            _apply_updates(document, updates)
            await session.flush()
        return document

    source = await _get_source(session, source_domain)
    document = SourceDocument(
        source_id=source.id,
        company_symbol=company_symbol,
        document_type=document_type,
        title=source_document_title or _document_title_from_url(source_document_url, f'{company_symbol}-{document_type}'),
        document_date=source_document_date,
        document_url=source_document_url,
        classification=source.classification,
        source_confidence=source.trust_score,
        status='seeded',
    )
    session.add(document)
    await session.flush()
    return document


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
        status='running',
        requested_from_date=requested_from_date,
        requested_to_date=requested_to_date,
        notes=notes,
    )
    session.add(run)
    await session.flush()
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
        raise ValueError(f'Ingestion run not found: {run_id}')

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
    commit: bool = True,
) -> RawHttpPayload:
    source = await _get_source(session, source_domain)

    existing = await session.scalar(
        select(RawHttpPayload).where(
            RawHttpPayload.request_method == metadata.get('request_method', 'GET'),
            RawHttpPayload.request_url == metadata['request_url'],
            RawHttpPayload.payload_sha256 == metadata['payload_sha256'],
        )
    )
    if existing is not None:
        if existing.ingestion_run_id is None and ingestion_run_id is not None:
            existing.ingestion_run_id = ingestion_run_id
            if commit:
                await session.commit()
            else:
                await session.flush()
        return existing

    payload = RawHttpPayload(
        ingestion_run_id=ingestion_run_id,
        source_id=source.id,
        request_method=metadata.get('request_method', 'GET'),
        request_url=metadata['request_url'],
        response_status=metadata.get('status_code'),
        response_headers=metadata.get('headers'),
        content_type=metadata.get('content_type'),
        content_length=metadata.get('content_length'),
        payload_sha256=metadata['payload_sha256'],
        payload_path=metadata['payload_path'],
        is_duplicate=metadata.get('is_duplicate', False),
        parser_name=metadata.get('parser_name', source.parser_name),
        source_classification=metadata.get('source_classification', source.classification),
        source_confidence=metadata.get('source_confidence', source.trust_score),
        ssl_verification_enabled=metadata.get('ssl_verification_enabled', source.verify_ssl),
        error_message=metadata.get('error_message'),
    )
    session.add(payload)
    try:
        if commit:
            await session.commit()
        else:
            await session.flush()
    except IntegrityError:
        await session.rollback()
        payload = await session.scalar(
            select(RawHttpPayload).where(
                RawHttpPayload.request_method == metadata.get('request_method', 'GET'),
                RawHttpPayload.request_url == metadata['request_url'],
                RawHttpPayload.payload_sha256 == metadata['payload_sha256'],
            )
        )
        if payload is None:
            raise
        return payload

    return payload



async def store_raw_payloads(
    session: AsyncSession,
    *,
    source_domain: str,
    artifacts: list[dict],
    ingestion_run_id: str | None = None,
) -> list[str]:
    source = await _get_source(session, source_domain)

    deduped_artifacts: list[dict] = []
    seen_keys: set[tuple[str, str, str]] = set()
    for metadata in artifacts:
        key = (
            str(metadata.get('request_method', 'GET')),
            str(metadata['request_url']),
            str(metadata['payload_sha256']),
        )
        if key in seen_keys:
            continue
        seen_keys.add(key)
        deduped_artifacts.append(metadata)

    if not deduped_artifacts:
        return []

    request_urls = sorted({str(metadata['request_url']) for metadata in deduped_artifacts})
    existing_rows = await session.execute(
        select(
            RawHttpPayload.id,
            RawHttpPayload.request_method,
            RawHttpPayload.request_url,
            RawHttpPayload.payload_sha256,
            RawHttpPayload.ingestion_run_id,
        ).where(RawHttpPayload.request_url.in_(request_urls))
    )
    existing_by_key = {
        (str(row.request_method), str(row.request_url), str(row.payload_sha256)): (str(row.id), row.ingestion_run_id)
        for row in existing_rows
    }

    payload_ids: list[str] = []
    pending_inserts: list[dict[str, object]] = []
    pending_update_ids: list[str] = []

    for metadata in deduped_artifacts:
        request_method = str(metadata.get('request_method', 'GET'))
        request_url = str(metadata['request_url'])
        payload_sha256 = str(metadata['payload_sha256'])
        key = (request_method, request_url, payload_sha256)
        existing = existing_by_key.get(key)
        if existing is not None:
            payload_id, existing_run_id = existing
            payload_ids.append(payload_id)
            if existing_run_id is None and ingestion_run_id is not None:
                pending_update_ids.append(payload_id)
            continue

        payload_id = str(uuid4())
        payload_ids.append(payload_id)
        pending_inserts.append(
            {
                'id': payload_id,
                'ingestion_run_id': ingestion_run_id,
                'source_id': source.id,
                'request_method': request_method,
                'request_url': request_url,
                'response_status': metadata.get('status_code'),
                'response_headers': metadata.get('headers'),
                'content_type': metadata.get('content_type'),
                'content_length': metadata.get('content_length'),
                'payload_sha256': payload_sha256,
                'payload_path': metadata['payload_path'],
                'is_duplicate': metadata.get('is_duplicate', False),
                'parser_name': metadata.get('parser_name', source.parser_name),
                'source_classification': metadata.get('source_classification', source.classification),
                'source_confidence': metadata.get('source_confidence', source.trust_score),
                'ssl_verification_enabled': metadata.get('ssl_verification_enabled', source.verify_ssl),
                'error_message': metadata.get('error_message'),
            }
        )

    if pending_inserts:
        await session.execute(insert(RawHttpPayload), pending_inserts)
    if pending_update_ids:
        await session.execute(
            update(RawHttpPayload)
            .where(RawHttpPayload.id.in_(pending_update_ids))
            .values(ingestion_run_id=ingestion_run_id)
        )
    await session.flush()
    return payload_ids


async def upsert_company_universe(
    session: AsyncSession,
    *,
    symbol: str,
    company_name: str,
    sector: str | None,
    source_domain: str,
    website_url: str | None = None,
    investor_relations_url: str | None = None,
) -> ListedCompany:
    existing = await session.scalar(select(ListedCompany).where(ListedCompany.symbol == symbol))
    if existing is None:
        company = ListedCompany(
            symbol=symbol,
            company_name=company_name,
            sector=sector,
            website_url=website_url,
            investor_relations_url=investor_relations_url,
            source_domain=source_domain,
        )
        session.add(company)
        await session.commit()
        await session.refresh(company)
        return company

    existing.company_name = company_name
    existing.sector = sector
    existing.source_domain = source_domain
    if website_url:
        existing.website_url = website_url
    if investor_relations_url:
        existing.investor_relations_url = investor_relations_url
    await session.commit()
    await session.refresh(existing)
    return existing


async def upsert_company_aliases(session: AsyncSession, *, records: list[AliasRecord]) -> int:
    written = 0

    for record in records:
        existing = await session.scalar(
            select(CompanyAlias).where(
                CompanyAlias.company_symbol == record.company_symbol,
                CompanyAlias.alias_value == record.alias_value,
            )
        )
        payload = {
            'alias_type': record.alias_type,
            'normalized_value': record.normalized_value,
            'source_domain': record.source_domain,
            'is_active': record.is_active,
            'notes': record.notes,
        }

        if existing is None:
            session.add(
                CompanyAlias(
                    company_symbol=record.company_symbol,
                    alias_value=record.alias_value,
                    **payload,
                )
            )
            written += 1
            continue

        if _apply_updates(existing, payload):
            written += 1

    await session.commit()
    return written


async def upsert_financial_periods(session: AsyncSession, *, records: list[FinancialPeriodRecord]) -> int:
    written = 0

    for record in records:
        source = await _get_source(session, record.source_domain)
        source_document = await _resolve_or_create_source_document(
            session,
            source_domain=record.source_domain,
            company_symbol=record.company_symbol,
            source_document_id=record.source_document_id,
            source_document_url=record.source_document_url,
            source_document_title=record.source_document_title,
            source_document_date=record.source_document_date,
            document_type='financial_report',
        )
        source_document_id = source_document.id if source_document is not None else None

        existing = await session.scalar(
            select(FinancialPeriod).where(
                FinancialPeriod.company_symbol == record.company_symbol,
                FinancialPeriod.fiscal_year == record.fiscal_year,
                FinancialPeriod.period_type == record.period_type,
                FinancialPeriod.source_document_id == source_document_id,
            )
        )
        payload = {
            'period_label': record.period_label,
            'period_start': record.period_start,
            'period_end': record.period_end,
            'publication_date': record.publication_date,
            'currency': record.currency,
            'accounting_standard': record.accounting_standard,
            'source_id': source.id,
            'source_document_id': source_document_id,
            'extraction_method': record.extraction_method,
            'coverage_ratio': record.coverage_ratio,
            'quality_flag': record.quality_flag,
            'metadata_json': record.metadata_json,
        }

        if existing is None:
            session.add(
                FinancialPeriod(
                    company_symbol=record.company_symbol,
                    fiscal_year=record.fiscal_year,
                    period_type=record.period_type,
                    **payload,
                )
            )
            written += 1
            continue

        if _apply_updates(existing, payload):
            written += 1

    await session.commit()
    return written


async def upsert_financial_statement_lines(session: AsyncSession, *, records: list[FinancialStatementLineRecord]) -> int:
    written = 0

    for record in records:
        source = await _get_source(session, record.source_domain)
        source_document = await _resolve_or_create_source_document(
            session,
            source_domain=record.source_domain,
            company_symbol=record.company_symbol,
            source_document_id=record.source_document_id,
            source_document_url=record.source_document_url,
            source_document_title=record.source_document_title,
            source_document_date=record.source_document_date,
            document_type='financial_statement',
        )
        source_document_id = source_document.id if source_document is not None else None

        existing = await session.scalar(
            select(FinancialStatementLine).where(
                FinancialStatementLine.company_symbol == record.company_symbol,
                FinancialStatementLine.fiscal_year == record.fiscal_year,
                FinancialStatementLine.statement_type == record.statement_type,
                FinancialStatementLine.line_code == record.line_code,
                FinancialStatementLine.source_document_id == source_document_id,
            )
        )
        payload = {
            'line_label': record.line_label,
            'amount': record.amount,
            'currency': record.currency,
            'source_id': source.id,
            'source_document_id': source_document_id,
            'quality_flag': record.quality_flag,
        }

        if existing is None:
            session.add(
                FinancialStatementLine(
                    company_symbol=record.company_symbol,
                    fiscal_year=record.fiscal_year,
                    statement_type=record.statement_type,
                    line_code=record.line_code,
                    **payload,
                )
            )
            written += 1
            continue

        if _apply_updates(existing, payload):
            written += 1

    await session.commit()
    return written


async def upsert_dividends(session: AsyncSession, *, records: list[DividendRecord]) -> int:
    written = 0

    for record in records:
        source = await _get_source(session, record.source_domain)
        source_document = await _resolve_or_create_source_document(
            session,
            source_domain=record.source_domain,
            company_symbol=record.company_symbol,
            source_document_id=record.source_document_id,
            source_document_url=record.source_document_url,
            source_document_title=record.source_document_title,
            source_document_date=record.source_document_date,
            document_type='dividend_notice',
        )
        source_document_id = source_document.id if source_document is not None else None

        candidate_query = select(Dividend).where(
            Dividend.company_symbol == record.company_symbol,
            Dividend.fiscal_year == record.fiscal_year,
            Dividend.dividend_type == record.dividend_type,
        )
        existing = None
        for candidate in (await session.scalars(candidate_query.order_by(Dividend.updated_at.desc(), Dividend.created_at.desc(), Dividend.id.asc()))).all():
            if _dividend_event_matches(candidate, record):
                existing = candidate
                break

        resolved_source_document_id = source_document_id
        if existing is not None and existing.source_document_id is not None:
            resolved_source_document_id = existing.source_document_id

        payload = {
            'dividend_per_share': record.dividend_per_share,
            'gross_amount_total': record.gross_amount_total,
            'payout_ratio': record.payout_ratio,
            'currency': record.currency,
            'declaration_date': record.declaration_date,
            'ex_date': record.ex_date,
            'record_date': record.record_date,
            'payment_date': record.payment_date,
            'source_id': source.id,
            'source_document_id': resolved_source_document_id,
            'quality_flag': record.quality_flag,
            'notes': record.notes,
        }

        if existing is None:
            session.add(
                Dividend(
                    company_symbol=record.company_symbol,
                    fiscal_year=record.fiscal_year,
                    dividend_type=record.dividend_type,
                    **payload,
                )
            )
            written += 1
            continue

        if _apply_updates(existing, payload):
            written += 1

    await session.commit()
    return written


async def resolve_gaps(
    session: AsyncSession,
    *,
    source_domain: str,
    gap_type: str,
    company_symbol: str | None = None,
    gap_year: int | None = None,
    reference_url: str | None = None,
) -> int:
    source = await _get_source(session, source_domain)

    query = update(IngestionGap).where(
        IngestionGap.source_id == source.id,
        IngestionGap.status == 'open',
        IngestionGap.gap_type == gap_type,
    )
    if company_symbol is None:
        query = query.where(IngestionGap.company_symbol.is_(None))
    else:
        query = query.where(IngestionGap.company_symbol == company_symbol)
    if gap_year is None:
        query = query.where(IngestionGap.gap_year.is_(None))
    else:
        query = query.where(IngestionGap.gap_year == gap_year)
    if reference_url is not None:
        query = query.where(IngestionGap.reference_url == reference_url)

    result = await session.execute(query.values(status='resolved', resolved_at=datetime.now(timezone.utc)))
    await session.commit()
    return int(result.rowcount or 0)


async def dedupe_dividends(session: AsyncSession) -> int:
    rows = await session.execute(
        select(Dividend).order_by(
            Dividend.company_symbol.asc(),
            Dividend.fiscal_year.asc(),
            Dividend.dividend_type.asc(),
            Dividend.created_at.asc(),
            Dividend.id.asc(),
        )
    )
    dividends = list(rows.scalars().all())

    grouped: dict[tuple[object, ...], list[Dividend]] = {}
    for dividend in dividends:
        key = (
            dividend.company_symbol,
            dividend.fiscal_year,
            dividend.dividend_type,
            dividend.currency,
            dividend.declaration_date,
            dividend.ex_date,
            dividend.record_date,
            dividend.payment_date,
            dividend.dividend_per_share,
            dividend.gross_amount_total,
        )
        grouped.setdefault(key, []).append(dividend)

    victim_ids: list[str] = []
    for records in grouped.values():
        if len(records) <= 1:
            continue
        victim_ids.extend(record.id for record in records[1:])

    if not victim_ids:
        return 0

    await session.execute(delete(Dividend).where(Dividend.id.in_(victim_ids)))
    await session.commit()
    return len(victim_ids)


async def insert_market_prices(
    session: AsyncSession,
    *,
    source_domain: str,
    records: list[PriceRecord],
    source_payload_id: str | None,
    commit: bool = True,
) -> int:
    source = await _get_source(session, source_domain)

    if not records:
        return 0

    deduped_records: dict[tuple[str, date], PriceRecord] = {}
    for record in records:
        deduped_records[(record.symbol, record.trade_date)] = record

    symbols = sorted({symbol for symbol, _ in deduped_records})
    trade_dates = [trade_date for _, trade_date in deduped_records]
    existing_rows = await session.execute(
        select(MarketPriceDaily.company_symbol, MarketPriceDaily.trade_date).where(
            MarketPriceDaily.source_id == source.id,
            MarketPriceDaily.company_symbol.in_(symbols),
            MarketPriceDaily.trade_date >= min(trade_dates),
            MarketPriceDaily.trade_date <= max(trade_dates),
        )
    )
    existing_keys = {(company_symbol, trade_date) for company_symbol, trade_date in existing_rows.all()}

    payloads: list[dict[str, object]] = []
    for key, record in deduped_records.items():
        if key in existing_keys:
            continue
        payloads.append(
            {
                'id': str(uuid4()),
                'company_symbol': record.symbol,
                'trade_date': record.trade_date,
                'open_price': record.open_price,
                'high_price': record.high_price,
                'low_price': record.low_price,
                'close_price': record.close_price,
                'volume': record.volume,
                'value_traded': record.value_traded,
                'source_id': source.id,
                'source_payload_id': source_payload_id,
            }
        )

    if not payloads:
        return 0

    await session.execute(insert(MarketPriceDaily), payloads)
    if commit:
        await session.commit()
    else:
        await session.flush()
    return len(payloads)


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
                SourceDocument.document_type == record.document_type,
                SourceDocument.company_symbol == record.company_symbol,
            )
        )
        if existing is not None:
            updates = {}
            if record.title and existing.title != record.title:
                updates['title'] = record.title
            if record.document_date is not None and existing.document_date != record.document_date:
                updates['document_date'] = record.document_date
            if record.discovered_from_url and existing.discovered_from_url != record.discovered_from_url:
                updates['discovered_from_url'] = record.discovered_from_url
            if record.mime_type and existing.mime_type != record.mime_type:
                updates['mime_type'] = record.mime_type
            if existing.classification != record.classification:
                updates['classification'] = record.classification
            if existing.source_confidence != record.confidence:
                updates['source_confidence'] = record.confidence

            if updates:
                _apply_updates(existing, updates)
                inserted += 1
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
                mime_type=record.mime_type,
                classification=record.classification,
                source_confidence=record.confidence,
                status='discovered',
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
    status: str = 'open',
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
