from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import func, select

from app.db import Base
from app.db.models import CitationRecord, CompanyAlias, Dividend, DocumentChunk, FinancialPeriod, FinancialStatementLine, IngestionGap, ListedCompany, MarketPriceDaily, RawHttpPayload, SourceDocument
from app.ingestion.repository import (
    insert_documents,
    insert_market_prices,
    insert_gap,
    store_raw_payloads,
    store_raw_payload,
    resolve_gaps,
    sync_source_registry,
    upsert_company_aliases,
    upsert_dividends,
    upsert_financial_periods,
    upsert_financial_statement_lines,
)
from app.ingestion.types import AliasRecord, DividendRecord, DocumentRecord, FinancialPeriodRecord, FinancialStatementLineRecord, PriceRecord
from app.knowledge.service import KnowledgeService
from app.knowledge.types import DocumentIngestRequest


async def test_foundational_repository_upserts_are_idempotent(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw['bind']
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async with sqlite_async_session_factory() as session:
        await sync_source_registry(session)
        session.add(ListedCompany(symbol='SNTS', company_name='Sonatel', source_domain='brvm.org'))
        await session.commit()

        alias_written = await upsert_company_aliases(
            session,
            records=[
                AliasRecord(
                    company_symbol='SNTS',
                    alias_value='Sonatel',
                    normalized_value='SONATEL',
                    source_domain='brvm.org',
                ),
                AliasRecord(
                    company_symbol='SNTS',
                    alias_value='Sonatel SA',
                    normalized_value='SONATEL SA',
                    source_domain='brvm.org',
                ),
            ],
        )
        assert alias_written == 2
        assert await upsert_company_aliases(
            session,
            records=[
                AliasRecord(
                    company_symbol='SNTS',
                    alias_value='Sonatel',
                    normalized_value='SONATEL',
                    source_domain='brvm.org',
                ),
                AliasRecord(
                    company_symbol='SNTS',
                    alias_value='Sonatel SA',
                    normalized_value='SONATEL SA',
                    source_domain='brvm.org',
                ),
            ],
        ) == 0

        period_written = await upsert_financial_periods(
            session,
            records=[
                FinancialPeriodRecord(
                    company_symbol='SNTS',
                    fiscal_year=2024,
                    source_domain='emitteurs',
                    period_label='FY 2024',
                    source_document_url='https://example.com/sonatel-2024.pdf',
                    source_document_title='Sonatel 2024 Report',
                )
            ],
        )
        assert period_written == 1
        assert await upsert_financial_periods(
            session,
            records=[
                FinancialPeriodRecord(
                    company_symbol='SNTS',
                    fiscal_year=2024,
                    source_domain='emitteurs',
                    period_label='FY 2024',
                    source_document_url='https://example.com/sonatel-2024.pdf',
                    source_document_title='Sonatel 2024 Report',
                )
            ],
        ) == 0

        line_written = await upsert_financial_statement_lines(
            session,
            records=[
                FinancialStatementLineRecord(
                    company_symbol='SNTS',
                    fiscal_year=2024,
                    statement_type='income_statement',
                    line_code='revenue',
                    line_label='Revenue',
                    amount=Decimal('1776443'),
                    source_domain='emitteurs',
                    source_document_url='https://example.com/sonatel-2024.pdf',
                    source_document_title='Sonatel 2024 Report',
                )
            ],
        )
        assert line_written == 1

        dividend_written = await upsert_dividends(
            session,
            records=[
                DividendRecord(
                    company_symbol='SNTS',
                    fiscal_year=2024,
                    dividend_per_share=Decimal('1655'),
                    gross_amount_total=Decimal('183900000000'),
                    payout_ratio=0.76,
                    source_domain='emitteurs',
                    source_document_url='https://example.com/sonatel-2024.pdf',
                    source_document_title='Sonatel 2024 Report',
                )
            ],
        )
        assert dividend_written == 1
        assert await upsert_dividends(
            session,
            records=[
                DividendRecord(
                    company_symbol='SNTS',
                    fiscal_year=2024,
                    dividend_per_share=Decimal('1655'),
                    gross_amount_total=Decimal('183900000000'),
                    payout_ratio=0.76,
                    source_domain='emitteurs',
                    source_document_url='https://example.com/sonatel-2024.pdf',
                    source_document_title='Sonatel 2024 Report',
                )
            ],
        ) == 0

        alias_count = await session.scalar(select(func.count()).select_from(CompanyAlias))
        period_count = await session.scalar(select(func.count()).select_from(FinancialPeriod))
        line_count = await session.scalar(select(func.count()).select_from(FinancialStatementLine))
        dividend_count = await session.scalar(select(func.count()).select_from(Dividend))
        document_count = await session.scalar(select(func.count()).select_from(SourceDocument))

        assert alias_count == 2
        assert period_count == 1
        assert line_count == 1
        assert dividend_count == 1
        assert document_count == 1


async def test_foundational_repository_dividend_upserts_dedupe_economic_event(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw['bind']
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async with sqlite_async_session_factory() as session:
        await sync_source_registry(session)

        first_written = await upsert_dividends(
            session,
            records=[
                DividendRecord(
                    company_symbol='SPHC',
                    fiscal_year=2024,
                    dividend_per_share=Decimal('368'),
                    source_domain='richbourse.com',
                    gross_amount_total=Decimal('9405345840'),
                    payment_date=date(2025, 7, 17),
                    source_document_url='https://example.com/sphc-dividend-a.pdf',
                    source_document_title='SPHC dividend A',
                    source_document_date=date(2025, 7, 3),
                )
            ],
        )
        second_written = await upsert_dividends(
            session,
            records=[
                DividendRecord(
                    company_symbol='SPHC',
                    fiscal_year=2024,
                    dividend_per_share=Decimal('368'),
                    source_domain='richbourse.com',
                    gross_amount_total=Decimal('9405345840'),
                    payment_date=date(2025, 7, 17),
                    source_document_url='https://example.com/sphc-dividend-b.pdf',
                    source_document_title='SPHC dividend B',
                    source_document_date=date(2025, 7, 3),
                )
            ],
        )

        count = await session.scalar(select(func.count()).select_from(Dividend).where(Dividend.company_symbol == 'SPHC'))

        assert first_written == 1
        assert second_written == 0
        assert count == 1


async def test_resolve_gaps_marks_universe_gap_resolved(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw['bind']
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async with sqlite_async_session_factory() as session:
        await sync_source_registry(session)
        await insert_gap(
            session,
            source_domain='brvm.org',
            gap_type='universe_gap',
            details='BRVM universe fetch failed: 404',
            reference_url='https://www.brvm.org/api/universe.csv',
        )

        resolved = await resolve_gaps(
            session,
            source_domain='brvm.org',
            gap_type='universe_gap',
            reference_url='https://www.brvm.org/api/universe.csv',
        )

        gap_count = await session.scalar(select(func.count()).select_from(IngestionGap))
        open_gaps = await session.scalar(
            select(func.count()).select_from(IngestionGap).where(IngestionGap.status == 'open')
        )

        assert resolved == 1
        assert gap_count == 1
        assert open_gaps == 0


async def test_insert_market_prices_batches_and_remains_idempotent(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw['bind']
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async with sqlite_async_session_factory() as session:
        await sync_source_registry(session)
        session.add(ListedCompany(symbol='SNTS', company_name='Sonatel', source_domain='brvm.org'))
        await session.commit()

        records = [
            PriceRecord('SNTS', date(2024, 12, 30), Decimal('16800'), Decimal('17100'), Decimal('16650'), Decimal('17050'), 120000, Decimal('2046000000'), 'brvm.org'),
            PriceRecord('SNTS', date(2024, 12, 30), Decimal('16800'), Decimal('17100'), Decimal('16650'), Decimal('17050'), 120000, Decimal('2046000000'), 'brvm.org'),
            PriceRecord('SNTS', date(2024, 12, 31), Decimal('17150'), Decimal('17420'), Decimal('17010'), Decimal('17380'), 122500, Decimal('2129050000'), 'brvm.org'),
        ]

        written = await insert_market_prices(
            session,
            source_domain='brvm.org',
            source_payload_id=None,
            records=records,
        )
        assert written == 2

        written_again = await insert_market_prices(
            session,
            source_domain='brvm.org',
            source_payload_id=None,
            records=records,
        )
        assert written_again == 0

        count = await session.scalar(select(func.count()).select_from(MarketPriceDaily))
        assert count == 2



async def test_store_raw_payload_supports_batched_commit(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw['bind']
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async with sqlite_async_session_factory() as session:
        await sync_source_registry(session)

        metadata_a = {
            'request_method': 'GET',
            'request_url': 'https://example.com/prices?page=1',
            'status_code': 200,
            'headers': {'content-type': 'text/html'},
            'content_type': 'text/html',
            'content_length': 12,
            'payload_sha256': 'a' * 64,
            'payload_path': '/tmp/payload-a.bin',
        }
        metadata_b = {
            'request_method': 'GET',
            'request_url': 'https://example.com/prices?page=2',
            'status_code': 200,
            'headers': {'content-type': 'text/html'},
            'content_type': 'text/html',
            'content_length': 12,
            'payload_sha256': 'b' * 64,
            'payload_path': '/tmp/payload-b.bin',
        }

        first = await store_raw_payload(session, source_domain='richbourse.com', metadata=metadata_a, commit=False)
        duplicate = await store_raw_payload(session, source_domain='richbourse.com', metadata=metadata_a, commit=False)
        second = await store_raw_payload(session, source_domain='richbourse.com', metadata=metadata_b, commit=False)

        assert duplicate.id == first.id
        assert first.id != second.id
        assert await session.scalar(select(func.count()).select_from(RawHttpPayload)) == 2

        await session.commit()

        assert await session.scalar(select(func.count()).select_from(RawHttpPayload)) == 2


async def test_store_raw_payloads_batches_existing_and_new_rows(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw['bind']
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async with sqlite_async_session_factory() as session:
        await sync_source_registry(session)

        artifacts = [
            {
                'request_method': 'GET',
                'request_url': 'https://example.com/prices?page=1',
                'status_code': 200,
                'headers': {'content-type': 'text/html'},
                'content_type': 'text/html',
                'content_length': 12,
                'payload_sha256': 'a' * 64,
                'payload_path': '/tmp/payload-a.bin',
            },
            {
                'request_method': 'GET',
                'request_url': 'https://example.com/prices?page=1',
                'status_code': 200,
                'headers': {'content-type': 'text/html'},
                'content_type': 'text/html',
                'content_length': 12,
                'payload_sha256': 'a' * 64,
                'payload_path': '/tmp/payload-a.bin',
            },
            {
                'request_method': 'GET',
                'request_url': 'https://example.com/prices?page=2',
                'status_code': 200,
                'headers': {'content-type': 'text/html'},
                'content_type': 'text/html',
                'content_length': 12,
                'payload_sha256': 'b' * 64,
                'payload_path': '/tmp/payload-b.bin',
            },
        ]

        payload_ids = await store_raw_payloads(
            session,
            source_domain='richbourse.com',
            artifacts=artifacts,
            ingestion_run_id='run-1',
        )
        await session.commit()

        assert len(payload_ids) == 2
        assert len(set(payload_ids)) == 2
        assert await session.scalar(select(func.count()).select_from(RawHttpPayload)) == 2

        payload_ids_again = await store_raw_payloads(
            session,
            source_domain='richbourse.com',
            artifacts=artifacts,
            ingestion_run_id='run-2',
        )
        await session.commit()

        assert payload_ids_again == payload_ids
        assert await session.scalar(select(func.count()).select_from(RawHttpPayload)) == 2


async def test_insert_document_chunks_replace_existing_purges_stale_rows(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw['bind']
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async with sqlite_async_session_factory() as session:
        await sync_source_registry(session)
        await insert_documents(
            session,
            source_domain='brvm.org',
            records=[
                DocumentRecord(
                    source_domain='brvm.org',
                    document_url='https://example.com/snts-2024.pdf',
                    title='SNTS Annual Report 2024',
                    document_type='annual_report',
                    company_symbol='SNTS',
                    document_date=date(2024, 12, 31),
                    classification='official',
                    confidence=0.95,
                    mime_type='application/pdf',
                )
            ],
        )
        document = await session.scalar(select(SourceDocument).where(SourceDocument.document_url == 'https://example.com/snts-2024.pdf'))
        assert document is not None

        service = KnowledgeService(embedding_backend='hash')
        first_result = await service.ingest_document(
            session,
            DocumentIngestRequest(
                source_document_id=document.id,
                company_symbol='SNTS',
                source_domain='brvm.org',
                doc_type='annual_report',
                document_date=date(2024, 12, 31),
                document_checksum='checksum-1',
                source_confidence=0.95,
                text_content=' '.join(['sonatel', 'croissance', 'resultat', 'brvm'] * 400),
            ),
        )
        first_chunk_count = await session.scalar(
            select(func.count()).select_from(DocumentChunk).where(DocumentChunk.source_document_id == document.id)
        )
        assert int(first_chunk_count or 0) >= 2
        assert first_result['chunks'] == first_chunk_count

        first_chunk = await session.scalar(
            select(DocumentChunk).where(DocumentChunk.source_document_id == document.id).order_by(DocumentChunk.chunk_index.asc())
        )
        assert first_chunk is not None
        session.add(
            CitationRecord(
                query_text='Quel est le resultat net 2024 ?',
                company_symbol='SNTS',
                chunk_id=first_chunk.id,
                source_document_id=document.id,
                score=0.98,
            )
        )
        await session.commit()

        second_result = await service.ingest_document(
            session,
            DocumentIngestRequest(
                source_document_id=document.id,
                company_symbol='SNTS',
                source_domain='brvm.org',
                doc_type='annual_report',
                document_date=date(2024, 12, 31),
                document_checksum='checksum-2',
                source_confidence=0.95,
                text_content=' '.join(['dividende', 'cash', 'flux'] * 120),
            ),
            replace_existing_chunks=True,
        )

        chunk_count = await session.scalar(
            select(func.count()).select_from(DocumentChunk).where(DocumentChunk.source_document_id == document.id)
        )
        citation_count = await session.scalar(
            select(func.count()).select_from(CitationRecord).where(CitationRecord.source_document_id == document.id)
        )
        assert int(chunk_count or 0) == 1
        assert int(citation_count or 0) == 0
        assert second_result['chunks'] == 1
        assert second_result['embeddings'] == 1

        empty_result = await service.ingest_document(
            session,
            DocumentIngestRequest(
                source_document_id=document.id,
                company_symbol='SNTS',
                source_domain='brvm.org',
                doc_type='annual_report',
                document_date=date(2024, 12, 31),
                document_checksum='checksum-3',
                source_confidence=0.95,
                text_content='',
            ),
            replace_existing_chunks=True,
        )
        empty_chunk_count = await session.scalar(
            select(func.count()).select_from(DocumentChunk).where(DocumentChunk.source_document_id == document.id)
        )
        assert int(empty_chunk_count or 0) == 0
        assert empty_result['chunks'] == 0
        assert empty_result['embeddings'] == 0
