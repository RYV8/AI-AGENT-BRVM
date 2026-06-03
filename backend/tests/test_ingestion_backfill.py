from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from datetime import date
from decimal import Decimal

import app.ingestion.backfill as ingestion_backfill
from app.ingestion.backfill import _filter_documents_for_company, _filter_documents_for_year, _static_document_candidates
from app.ingestion.types import DocumentRecord, IngestionOutcome, PriceRecord


def test_filter_documents_for_company_strict_mode_rejects_richbourse_misattribution() -> None:
    record = DocumentRecord(
        source_domain='richbourse.com',
        document_url='https://www.richbourse.com/common/actualite/afficher-fichier/29-08-2025-africa-global-logistics-ci-etats-financiers-exercice-2024',
        title='AFRICA GLOBAL LOGISTICS CI : Etats financiers - Exercice 2024',
        document_type='secondary_publication_notice',
        company_symbol='SDCC',
        discovered_from_url='https://www.richbourse.com/common/actualite/index/SDSC',
        classification='secondary',
        confidence=0.7,
        mime_type='application/pdf',
    )

    filtered = _filter_documents_for_company(
        [record],
        'SDCC',
        trust_assigned_symbol=False,
        include_discovered_from_url=False,
    )

    assert filtered == []


def test_filter_documents_for_company_strict_mode_keeps_alias_match() -> None:
    record = DocumentRecord(
        source_domain='richbourse.com',
        document_url='https://www.richbourse.com/common/actualite/afficher-fichier/18-04-2025-sonatel-sn-rapport-dactivites-annuel-exercice-2024',
        title="SONATEL SN : Rapport d'activites annuel - Exercice 2024",
        document_type='secondary_publication_notice',
        company_symbol='SNTS',
        discovered_from_url='https://www.richbourse.com/common/actualite/index/SNTS',
        classification='secondary',
        confidence=0.7,
        mime_type='application/pdf',
    )

    filtered = _filter_documents_for_company(
        [record],
        'SNTS',
        trust_assigned_symbol=False,
        include_discovered_from_url=False,
    )

    assert len(filtered) == 1
    assert filtered[0].company_symbol == 'SNTS'


def test_filter_documents_for_company_keeps_distinct_bulletin_notices_same_pdf() -> None:
    records = [
        DocumentRecord(
            source_domain='africabourse.com',
            document_url='https://www.africabourse.com/uploads/resourceDoc/example.pdf',
            title='BRVM - Paiement de dividendes - Exercice 2024 - NSIA BANQUE CI',
            document_type='secondary_dividend_notice',
            discovered_from_url='https://www.africabourse.com/bulletins-officiels-de-la-cote',
            classification='secondary',
            confidence=0.68,
            mime_type='application/pdf',
        ),
        DocumentRecord(
            source_domain='africabourse.com',
            document_url='https://www.africabourse.com/uploads/resourceDoc/example.pdf',
            title='NSBC - Etats financiers certifiés par les Commissaires Aux Comptes - Exercice 2024 - NSIA BANQUE CI',
            document_type='secondary_financial_notice',
            discovered_from_url='https://www.africabourse.com/bulletins-officiels-de-la-cote',
            classification='secondary',
            confidence=0.68,
            mime_type='application/pdf',
        ),
    ]

    filtered = _filter_documents_for_company(
        records,
        'NSBC',
        trust_assigned_symbol=False,
        include_discovered_from_url=False,
    )

    assert len(filtered) == 2
    assert all(item.company_symbol == 'NSBC' for item in filtered)



def test_filter_documents_for_year_keeps_anchored_africabourse_notice_without_explicit_fiscal_year() -> None:
    record = DocumentRecord(
        source_domain='africabourse.com',
        document_url='https://www.africabourse.com/uploads/resourceDoc/example.pdf',
        title='NSBC - Paiement de dividendes de 759,2612 F CFA par action, le 09/07/2025',
        document_type='secondary_dividend_notice',
        company_symbol='NSBC',
        document_date=date(2025, 6, 25),
        discovered_from_url='https://www.africabourse.com/bulletins-officiels-de-la-cote',
        classification='secondary',
        confidence=0.68,
        mime_type='application/pdf',
    )

    filtered = _filter_documents_for_year([record], 2024, anchor_dates={date(2025, 6, 24)})

    assert len(filtered) == 1
    assert filtered[0].company_symbol == 'NSBC'



async def test_run_price_backfill_10y_prefers_richbourse_before_other_sources(tmp_path, monkeypatch) -> None:
    calls: list[str] = []

    @asynccontextmanager
    async def _fake_optional_db_session():
        yield None

    class _RichCollector:
        def __init__(self, *args, **kwargs) -> None:  # noqa: ANN002, ANN003
            pass

        async def collect_prices(self, *, path_symbol: str, company_symbol: str, start_date: date, end_date: date):
            calls.append('rich')
            record = PriceRecord(
                symbol=company_symbol,
                trade_date=end_date,
                open_price=Decimal('100'),
                high_price=Decimal('101'),
                low_price=Decimal('99'),
                close_price=Decimal('100'),
                volume=10,
                value_traded=Decimal('1000'),
                source_domain='richbourse.com',
            )
            outcome = IngestionOutcome(source_domain='richbourse.com', run_type='prices_backfill', records_seen=1, records_written=1)
            return [record], outcome

    class _SikaCollector:
        def __init__(self, *args, **kwargs) -> None:  # noqa: ANN002, ANN003
            pass

        async def collect_prices(self, *, company_symbol: str, market_code: str | None = None):
            calls.append('sika')
            outcome = IngestionOutcome(source_domain='sikafinance.com', run_type='prices_backfill')
            return [], outcome

    class _BRVMCollector:
        def __init__(self, *args, **kwargs) -> None:  # noqa: ANN002, ANN003
            pass

        async def collect_prices(self, symbol: str, start_date: date, end_date: date):
            calls.append('brvm')
            outcome = IngestionOutcome(source_domain='brvm.org', run_type='prices_backfill')
            return [], outcome

    monkeypatch.setattr(ingestion_backfill, '_optional_db_session', _fake_optional_db_session)
    monkeypatch.setattr(ingestion_backfill, 'RichBourseCollector', _RichCollector)
    monkeypatch.setattr(ingestion_backfill, 'SikaFinanceCollector', _SikaCollector)
    monkeypatch.setattr(ingestion_backfill, 'BRVMCollector', _BRVMCollector)

    summary = await ingestion_backfill.run_price_backfill_10y(str(tmp_path), ['BICC'], end_date=date(2026, 4, 25))

    assert calls == ['rich']
    assert summary['symbols_failed'] == []
    assert summary['records_written'] == 1


async def test_run_price_backfill_10y_uses_brvm_only_after_richbourse_and_sika(tmp_path, monkeypatch) -> None:
    calls: list[str] = []

    @asynccontextmanager
    async def _fake_optional_db_session():
        yield None

    class _RichCollector:
        def __init__(self, *args, **kwargs) -> None:  # noqa: ANN002, ANN003
            pass

        async def collect_prices(self, *, path_symbol: str, company_symbol: str, start_date: date, end_date: date):
            calls.append('rich')
            outcome = IngestionOutcome(source_domain='richbourse.com', run_type='prices_backfill')
            return [], outcome

    class _SikaCollector:
        def __init__(self, *args, **kwargs) -> None:  # noqa: ANN002, ANN003
            pass

        async def collect_prices(self, *, company_symbol: str, market_code: str | None = None):
            calls.append('sika')
            outcome = IngestionOutcome(source_domain='sikafinance.com', run_type='prices_backfill')
            return [], outcome

    class _BRVMCollector:
        def __init__(self, *args, **kwargs) -> None:  # noqa: ANN002, ANN003
            pass

        async def collect_prices(self, symbol: str, start_date: date, end_date: date):
            calls.append('brvm')
            record = PriceRecord(
                symbol=symbol,
                trade_date=end_date,
                open_price=Decimal('200'),
                high_price=Decimal('205'),
                low_price=Decimal('195'),
                close_price=Decimal('201'),
                volume=20,
                value_traded=Decimal('4020'),
                source_domain='brvm.org',
            )
            outcome = IngestionOutcome(source_domain='brvm.org', run_type='prices_backfill', records_seen=1, records_written=1)
            return [record], outcome

    monkeypatch.setattr(ingestion_backfill, '_optional_db_session', _fake_optional_db_session)
    monkeypatch.setattr(ingestion_backfill, 'RichBourseCollector', _RichCollector)
    monkeypatch.setattr(ingestion_backfill, 'SikaFinanceCollector', _SikaCollector)
    monkeypatch.setattr(ingestion_backfill, 'BRVMCollector', _BRVMCollector)

    summary = await ingestion_backfill.run_price_backfill_10y(str(tmp_path), ['BICC'], end_date=date(2026, 4, 25))

    assert calls == ['rich', 'sika', 'brvm']
    assert summary['symbols_failed'] == []
    assert summary['records_written'] == 1


async def test_run_price_backfill_10y_limits_parallel_symbols_with_semaphore(tmp_path, monkeypatch) -> None:
    started: list[str] = []
    active = 0
    max_active = 0
    release = asyncio.Event()
    two_started = asyncio.Event()

    @asynccontextmanager
    async def _fake_optional_db_session():
        yield None

    class _RichCollector:
        def __init__(self, *args, **kwargs) -> None:  # noqa: ANN002, ANN003
            pass

        async def collect_prices(self, *, path_symbol: str, company_symbol: str, start_date: date, end_date: date):
            nonlocal active, max_active
            started.append(company_symbol)
            active += 1
            max_active = max(max_active, active)
            if len(started) == 2:
                two_started.set()
            try:
                await release.wait()
                record = PriceRecord(
                    symbol=company_symbol,
                    trade_date=end_date,
                    open_price=Decimal('100'),
                    high_price=Decimal('101'),
                    low_price=Decimal('99'),
                    close_price=Decimal('100'),
                    volume=10,
                    value_traded=Decimal('1000'),
                    source_domain='richbourse.com',
                )
                outcome = IngestionOutcome(source_domain='richbourse.com', run_type='prices_backfill', records_seen=1, records_written=1)
                return [record], outcome
            finally:
                active -= 1

    class _UnexpectedCollector:
        def __init__(self, *args, **kwargs) -> None:  # noqa: ANN002, ANN003
            pass

        async def collect_prices(self, *args, **kwargs):  # noqa: ANN002, ANN003
            raise AssertionError('fallback collector should not be called when RichBourse returns records')

    monkeypatch.setattr(ingestion_backfill, '_optional_db_session', _fake_optional_db_session)
    monkeypatch.setattr(ingestion_backfill, 'RichBourseCollector', _RichCollector)
    monkeypatch.setattr(ingestion_backfill, 'SikaFinanceCollector', _UnexpectedCollector)
    monkeypatch.setattr(ingestion_backfill, 'BRVMCollector', _UnexpectedCollector)

    task = asyncio.create_task(
        ingestion_backfill.run_price_backfill_10y(
            str(tmp_path),
            ['BICC', 'ETIT', 'SIBC'],
            end_date=date(2026, 4, 25),
            max_parallel_symbols=2,
        )
    )

    await asyncio.wait_for(two_started.wait(), timeout=1)
    assert len(started) == 2
    assert 'SIBC' not in started
    assert max_active == 2

    release.set()
    summary = await asyncio.wait_for(task, timeout=1)

    assert summary['symbols_failed'] == []
    assert summary['records_written'] == 3
    assert summary['db_records_written'] == 0
    assert max_active == 2
    assert set(started) == {'BICC', 'ETIT', 'SIBC'}



async def test_persist_document_run_does_not_open_candidate_gap_when_source_errors_exist(monkeypatch) -> None:
    calls: list[dict[str, object]] = []

    class _Run:
        id = 'run-1'

    async def _fake_start_ingestion_run(*args, **kwargs):  # noqa: ANN002, ANN003
        return _Run()

    async def _fake_persist_artifacts(*args, **kwargs):  # noqa: ANN002, ANN003
        return []

    async def _fake_insert_documents(*args, **kwargs):  # noqa: ANN002, ANN003
        return 1

    async def _fake_insert_gap(*args, **kwargs):  # noqa: ANN002, ANN003
        calls.append(kwargs)

    async def _fake_finish_ingestion_run(*args, **kwargs):  # noqa: ANN002, ANN003
        return None

    monkeypatch.setattr(ingestion_backfill, 'start_ingestion_run', _fake_start_ingestion_run)
    monkeypatch.setattr(ingestion_backfill, '_persist_artifacts', _fake_persist_artifacts)
    monkeypatch.setattr(ingestion_backfill, 'insert_documents', _fake_insert_documents)
    monkeypatch.setattr(ingestion_backfill, 'insert_gap', _fake_insert_gap)
    monkeypatch.setattr(ingestion_backfill, 'finish_ingestion_run', _fake_finish_ingestion_run)

    record = DocumentRecord(
        source_domain='emitteurs',
        document_url='https://www.sodeci.ci/publications/SODECI_RAPPORT_DE_GESTION_2024/',
        title='RAPPORT DE GESTION 2024',
        document_type='issuer_site_publication',
        company_symbol='SDCC',
        document_date=date(2025, 4, 30),
        discovered_from_url='https://www.sodeci.ci/',
        classification='official',
        confidence=0.9,
        mime_type='application/pdf',
    )
    outcome = IngestionOutcome(
        source_domain='emitteurs',
        run_type='documents_backfill',
        records_seen=1,
        records_written=1,
        errors=['Document index fetch failed: 404'],
    )

    result = await ingestion_backfill._persist_document_run(
        object(),
        symbol='SDCC',
        year=2024,
        records=[record],
        outcome=outcome,
    )

    assert result['db_records_written'] == 1
    assert calls == []

def test_static_document_candidates_use_bicibourse_publications_for_bicc() -> None:
    candidates = _static_document_candidates('BICC', {})
    urls = {index_url for _source_domain, index_url, _document_type in candidates}

    assert 'https://www.bicibourse.ci/nos-publications/' in urls
    assert 'https://www.bicibourse.ci/nos-publications/oeil-du-marche/' in urls
    assert 'https://www.bicibourse.ci/nos-publications/flash-news/' in urls
    assert 'https://bicici.ci/' in urls


def test_static_document_candidates_use_ecobank_group_ir_urls_for_etit() -> None:
    candidates = _static_document_candidates('ETIT', {})
    urls = {index_url for _source_domain, index_url, _document_type in candidates}

    assert 'https://ecobank.com/group/investor-relations' in urls
    assert 'https://ecobank.com/group/investor-relations/key-figures/annual-general-meeting' in urls
    assert 'https://ecobank.com/group/investor-relations/key-figures/dividend-policy' in urls
    assert all(not url.startswith('https://www.ecobank.com/') for url in urls)
