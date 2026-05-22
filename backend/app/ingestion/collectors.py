from __future__ import annotations

import asyncio
import re
import subprocess
from datetime import date
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit

from app.core.logging import get_logger
from app.ingestion.foundational import COMPANY_ALIAS_OVERRIDES, build_company_alias_records, normalize_alias_value
from app.ingestion.gaps import GapRecorder
from app.ingestion.http import IngestionHTTPClient
from app.ingestion.parsers import (
    UniverseEntry,
    parse_africabourse_bulletin_pdf_text,
    parse_africabourse_bulletins_officiels,
    parse_africabourse_publication_cards,
    parse_brvm_prices_csv,
    parse_document_links,
    parse_generated_jsp_pdf_feed,
    parse_richbourse_last_page,
    parse_richbourse_prices_html,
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

_YEAR_PATTERN = re.compile(r'(?:19|20)\d{2}')


_COMPANY_NAME_BY_SYMBOL: dict[str, str] = {
    'BICC': 'BICICI',
    'BOAB': 'BOA Benin',
    'BOAC': "BOA Cote d'Ivoire",
    'BOAN': 'BOA Niger',
    'CFAC': 'CFAO Motors CI',
    'CIEC': 'CIE',
    'ETIT': 'Ecobank Transnational',
    'NSBC': 'NSIA Banque CI',
    'ONTC': 'ONATEL Burkina Faso',
    'ORAC': 'Orange CI',
    'PALC': 'Palm CI',
    'SAFC': 'Safca',
    'SDCC': 'Sodeci',
    'SDSC': 'Africa Global Logistics CI',
    'SGBC': 'Societe Generale CI',
    'SHEC': 'Shell CI',
    'SIBC': 'SIB CI',
    'SNTS': 'Sonatel',
    'SPHC': 'SAPH',
    'STBC': 'Sitab',
    'TTLC': 'TotalEnergies CI',
}


def _company_aliases(symbol: str) -> set[str]:
    normalized_symbol = symbol.strip().upper()
    company_name = _COMPANY_NAME_BY_SYMBOL.get(normalized_symbol, normalized_symbol)
    alias_records = build_company_alias_records(
        normalized_symbol,
        company_name,
        source_domain='africabourse_classifier',
        extra_aliases=COMPANY_ALIAS_OVERRIDES.get(normalized_symbol, ()),
    )
    return {record.normalized_value for record in alias_records if record.normalized_value}


_COMPANY_ALIASES_BY_SYMBOL: dict[str, set[str]] = {
    symbol: _company_aliases(symbol)
    for symbol in _COMPANY_NAME_BY_SYMBOL
}


def _normalized_contains_alias(haystack: str, alias: str) -> bool:
    return f' {alias} ' in f' {haystack} '


_AFRICABOURSE_FINANCIAL_KEYWORDS: tuple[str, ...] = (
    'ETATS FINANCIERS',
    'ETAT FINANCIER',
    'RESULTATS FINANCIERS',
    'COMMUNICATION FINANCIERE',
    'RAPPORT ANNUEL',
    'RAPPORT D ACTIVITES',
    'RAPPORT DE GESTION',
    'ETATS DE SYNTHESE',
)

_AFRICABOURSE_DIVIDEND_KEYWORDS: tuple[str, ...] = (
    'PAIEMENT DE DIVIDENDES',
    'MISE EN PAIEMENT',
    'DIVIDENDE',
    'DIVIDENDES',
)


def _infer_company_symbol_from_values(*values: str | None) -> str | None:
    normalized_haystacks = [normalize_alias_value(value) for value in values if value]
    matches = [
        symbol
        for symbol, aliases in _COMPANY_ALIASES_BY_SYMBOL.items()
        if any(_normalized_contains_alias(haystack, alias) for haystack in normalized_haystacks for alias in aliases)
    ]
    if len(matches) == 1:
        return matches[0]
    return None


def _infer_company_symbol(document: DocumentRecord, *, extra_values: tuple[str, ...] = ()) -> str | None:
    if document.company_symbol:
        return document.company_symbol.strip().upper()

    return _infer_company_symbol_from_values(
        document.title,
        document.document_url,
        document.discovered_from_url,
        *extra_values,
    )


def _assign_company_symbol(document: DocumentRecord, *, extra_values: tuple[str, ...] = ()) -> DocumentRecord:
    inferred_symbol = _infer_company_symbol(document, extra_values=extra_values)
    if inferred_symbol is None or inferred_symbol == document.company_symbol:
        return document

    return DocumentRecord(
        source_domain=document.source_domain,
        document_url=document.document_url,
        title=document.title,
        document_type=document.document_type,
        company_symbol=inferred_symbol,
        document_date=document.document_date,
        discovered_from_url=document.discovered_from_url,
        classification=document.classification,
        confidence=document.confidence,
        mime_type=document.mime_type,
    )


def _assign_company_symbol_from_title(document: DocumentRecord) -> DocumentRecord:
    inferred_symbol = _infer_company_symbol_from_values(document.title)
    if inferred_symbol is None or inferred_symbol == document.company_symbol:
        return document

    return DocumentRecord(
        source_domain=document.source_domain,
        document_url=document.document_url,
        title=document.title,
        document_type=document.document_type,
        company_symbol=inferred_symbol,
        document_date=document.document_date,
        discovered_from_url=document.discovered_from_url,
        classification=document.classification,
        confidence=document.confidence,
        mime_type=document.mime_type,
    )


def _resolve_africabourse_document_type(document: DocumentRecord, *, pdf_text: str) -> str:
    if document.document_type != 'secondary_issuer_publication':
        return document.document_type

    normalized_content = normalize_alias_value(f'{document.title} {pdf_text}')
    if any(keyword in normalized_content for keyword in _AFRICABOURSE_FINANCIAL_KEYWORDS):
        return 'secondary_financial_notice'
    if any(keyword in normalized_content for keyword in _AFRICABOURSE_DIVIDEND_KEYWORDS):
        return 'secondary_dividend_notice'
    return document.document_type


def _classify_africabourse_pdf_document(document: DocumentRecord, *, pdf_text: str) -> DocumentRecord:
    title_symbol = _infer_company_symbol_from_values(document.title)
    inferred_symbol = _infer_company_symbol(document, extra_values=(pdf_text,))
    resolved_document_type = _resolve_africabourse_document_type(document, pdf_text=pdf_text)

    resolved_title = document.title
    if inferred_symbol is not None and title_symbol is None:
        resolved_title = f'{inferred_symbol} - {document.title}'

    if (
        inferred_symbol == document.company_symbol
        and resolved_document_type == document.document_type
        and resolved_title == document.title
    ):
        return document

    return DocumentRecord(
        source_domain=document.source_domain,
        document_url=document.document_url,
        title=resolved_title,
        document_type=resolved_document_type,
        company_symbol=inferred_symbol or document.company_symbol,
        document_date=document.document_date,
        discovered_from_url=document.discovered_from_url,
        classification=document.classification,
        confidence=document.confidence,
        mime_type=document.mime_type,
    )


def _matches_company_symbol(document: DocumentRecord, symbol: str) -> bool:
    inferred_symbol = _infer_company_symbol(document)
    if inferred_symbol is not None:
        return inferred_symbol == symbol

    normalized_haystacks = [
        normalize_alias_value(value)
        for value in (document.title, document.document_url, document.discovered_from_url)
        if value
    ]
    aliases = _COMPANY_ALIASES_BY_SYMBOL.get(symbol, _company_aliases(symbol))
    return any(_normalized_contains_alias(haystack, alias) for haystack in normalized_haystacks for alias in aliases)


def _filter_documents_for_company(documents: list[DocumentRecord], symbol: str) -> list[DocumentRecord]:
    normalized_symbol = symbol.strip().upper()
    filtered: list[DocumentRecord] = []
    seen: set[tuple[str, str, str | None, str | None]] = set()

    for document in documents:
        if not _matches_company_symbol(document, normalized_symbol):
            continue

        candidate = _assign_company_symbol(document)
        if candidate.company_symbol is None:
            candidate = DocumentRecord(
                source_domain=candidate.source_domain,
                document_url=candidate.document_url,
                title=candidate.title,
                document_type=candidate.document_type,
                company_symbol=normalized_symbol,
                document_date=candidate.document_date,
                discovered_from_url=candidate.discovered_from_url,
                classification=candidate.classification,
                confidence=candidate.confidence,
                mime_type=candidate.mime_type,
            )

        identity = (candidate.document_url, candidate.title, candidate.company_symbol, candidate.document_type)
        if identity in seen:
            continue
        seen.add(identity)
        filtered.append(candidate)

    return filtered


def _document_candidate_years(document: DocumentRecord) -> set[int]:
    years: set[int] = set()
    if document.document_date is not None:
        years.add(document.document_date.year)
    for value in (document.title, document.document_url, document.discovered_from_url):
        if value:
            years.update(int(token) for token in _YEAR_PATTERN.findall(value))
    return years


def _document_matches_africabourse_anchor_fallback(
    document: DocumentRecord,
    *,
    anchor_dates: set[date] | None,
) -> bool:
    if document.source_domain != 'africabourse.com':
        return False
    if document.document_type not in {'secondary_dividend_notice', 'secondary_financial_notice'}:
        return False
    if document.document_date is None or not anchor_dates:
        return False
    return any(abs((document.document_date - anchor_date).days) <= 1 for anchor_date in anchor_dates)


def _filter_documents_by_target_year(
    documents: list[DocumentRecord],
    target_year: int | None,
    *,
    anchor_dates: set[date] | None = None,
) -> list[DocumentRecord]:
    if target_year is None:
        return documents

    filtered: list[DocumentRecord] = []
    for document in documents:
        candidate_years = _document_candidate_years(document)
        if candidate_years and target_year not in candidate_years:
            if not _document_matches_africabourse_anchor_fallback(document, anchor_dates=anchor_dates):
                continue
        filtered.append(document)
    return filtered


_ISSUER_AJAX_FEED_PATTERN = re.compile(
    r"\$\.ajax\(\{.*?url\s*:\s*['\"](?P<url>[^'\"]*fetchdata_\d+\.jsp[^'\"]*)['\"].*?data\s*:\s*\{(?P<data>.*?)\}\s*,\s*success",
    flags=re.IGNORECASE | re.DOTALL,
)

_ISSUER_AJAX_PARAM_PATTERN = re.compile(r"(?P<key>[A-Za-z0-9_]+)\s*:\s*['\"](?P<value>[^'\"]*)['\"]")


def _extract_issuer_feed_request(index_url: str, payload: str) -> tuple[str, dict[str, str]] | None:
    match = _ISSUER_AJAX_FEED_PATTERN.search(payload)
    if not match:
        return None

    request_data = {key: value for key, value in _ISSUER_AJAX_PARAM_PATTERN.findall(match.group('data'))}
    if not request_data:
        return None

    return urljoin(index_url, match.group('url')), request_data


class BRVMCollector:
    def __init__(self, http_client: IngestionHTTPClient, raw_store: RawPayloadStore, gap_recorder: GapRecorder) -> None:
        self.http_client = http_client
        self.raw_store = raw_store
        self.gap_recorder = gap_recorder
        self.source = get_source('brvm.org')

    async def collect_prices(self, symbol: str, start_date: date, end_date: date) -> tuple[list[PriceRecord], IngestionOutcome]:
        outcome = IngestionOutcome(source_domain=self.source.domain, run_type='prices_backfill')
        date_issues = validate_date_range(start_date, end_date)
        if date_issues:
            for issue in date_issues:
                outcome.add_error(f'{issue.code}: {issue.detail}')
            return [], outcome

        url = f'https://www.brvm.org/api/prices/{symbol}.csv?from={start_date.isoformat()}&to={end_date.isoformat()}'
        cached = self.raw_store.lookup(url)
        if cached:
            payload = Path(cached['payload_path']).read_text(encoding='utf-8')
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
            message = f'BRVM fetch failed for {symbol}: {fetch_result.error_message or fetch_result.status_code}'
            outcome.add_error(message)
            self.gap_recorder.record(
                source_domain=self.source.domain,
                gap_type='price_gap',
                details=message,
                company_symbol=symbol,
                reference_url=url,
            )
            return [], outcome

        payload = fetch_result.body.decode('utf-8', errors='replace')
        records = parse_brvm_prices_csv(payload, symbol=symbol)

        valid_records: list[PriceRecord] = []
        for record in records:
            issues = validate_ohlcv(record)
            if issues:
                for issue in issues:
                    outcome.add_warning(f'{record.trade_date}: {issue.code}')
                continue
            valid_records.append(record)

        outcome.records_seen = len(records)
        outcome.records_written = len(valid_records)
        return valid_records, outcome

    async def collect_universe(self) -> tuple[list[UniverseEntry], IngestionOutcome]:
        outcome = IngestionOutcome(source_domain=self.source.domain, run_type='universe_backfill')
        url = 'https://www.brvm.org/api/universe.csv'

        cached = self.raw_store.lookup(url)
        if cached:
            payload = Path(cached['payload_path']).read_text(encoding='utf-8')
            entries = parse_universe_csv(payload)
            outcome.records_seen = len(entries)
            outcome.records_written = len(entries)
            outcome.artifacts.append(cached)
            return entries, outcome

        fetch_result = await self.http_client.fetch(url=url, source=self.source)
        metadata = self.raw_store.persist(
            source=self.source,
            fetch_result=fetch_result,
            parser_name='universe_csv_parser',
            classification=self.source.classification,
            confidence=self.source.trust_score,
        )
        outcome.artifacts.append(metadata)

        if not fetch_result.ok:
            message = f'BRVM universe fetch failed: {fetch_result.error_message or fetch_result.status_code}'
            outcome.add_error(message)
            return [], outcome

        entries = parse_universe_csv(fetch_result.body.decode('utf-8', errors='replace'))
        outcome.records_seen = len(entries)
        outcome.records_written = len(entries)
        return entries, outcome


class SikaFinanceCollector:
    def __init__(self, http_client: IngestionHTTPClient, raw_store: RawPayloadStore, gap_recorder: GapRecorder) -> None:
        self.http_client = http_client
        self.raw_store = raw_store
        self.gap_recorder = gap_recorder
        self.source = get_source('sikafinance.com')

    async def collect_prices(self, *, company_symbol: str, market_code: str | None = None) -> tuple[list[PriceRecord], IngestionOutcome]:
        outcome = IngestionOutcome(source_domain=self.source.domain, run_type='prices_backfill')
        target_code = market_code or company_symbol
        url = f'https://www.sikafinance.com/marches/historiques/{target_code}'

        cached = self.raw_store.lookup(url)
        if cached:
            payload = Path(cached['payload_path']).read_text(encoding='utf-8')
            records = parse_sikafinance_prices_html(payload, symbol=company_symbol)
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
            message = f'SikaFinance fetch failed for {company_symbol}: {fetch_result.error_message or fetch_result.status_code}'
            outcome.add_error(message)
            self.gap_recorder.record(
                source_domain=self.source.domain,
                gap_type='price_gap',
                details=message,
                company_symbol=company_symbol,
                reference_url=url,
            )
            return [], outcome

        records = parse_sikafinance_prices_html(fetch_result.body.decode('utf-8', errors='replace'), symbol=company_symbol)
        outcome.records_seen = len(records)
        outcome.records_written = len(records)
        return records, outcome


class RichBourseCollector:
    def __init__(
        self,
        http_client: IngestionHTTPClient,
        raw_store: RawPayloadStore,
        gap_recorder: GapRecorder,
        *,
        page_batch_size: int = 6,
    ) -> None:
        self.http_client = http_client
        self.raw_store = raw_store
        self.gap_recorder = gap_recorder
        self.source = get_source('richbourse.com')
        self.page_batch_size = max(1, page_batch_size)

    async def _load_price_page(
        self,
        *,
        url: str,
        page: int,
        company_symbol: str,
    ) -> tuple[int, str | None, list[PriceRecord], dict[str, object] | None, str | None]:
        cached = self.raw_store.lookup(url)
        if cached:
            payload = Path(cached['payload_path']).read_text(encoding='utf-8', errors='replace')
            return page, payload, parse_richbourse_prices_html(payload, symbol=company_symbol), cached, None

        fetch_result = await self.http_client.fetch(url=url, source=self.source)
        metadata = self.raw_store.persist(
            source=self.source,
            fetch_result=fetch_result,
            parser_name=self.source.parser_name,
            classification=self.source.classification,
            confidence=self.source.trust_score,
        )
        if not fetch_result.ok:
            message = f'RichBourse fetch failed for {company_symbol} page {page}: {fetch_result.error_message or fetch_result.status_code}'
            return page, None, [], metadata, message

        payload = fetch_result.body.decode('utf-8', errors='replace')
        return page, payload, parse_richbourse_prices_html(payload, symbol=company_symbol), metadata, None

    async def collect_prices(
        self,
        *,
        path_symbol: str,
        company_symbol: str,
        start_date: date,
        end_date: date,
    ) -> tuple[list[PriceRecord], IngestionOutcome]:
        outcome = IngestionOutcome(source_domain=self.source.domain, run_type='prices_backfill')
        base_url = f'https://www.richbourse.com/common/variation/historique/{path_symbol}'
        records_by_date: dict[date, PriceRecord] = {}

        first_page_number, first_payload, first_page_records, first_page_artifact, first_page_error = await self._load_price_page(
            url=base_url,
            page=1,
            company_symbol=company_symbol,
        )
        if first_page_artifact is not None:
            outcome.artifacts.append(first_page_artifact)
        if first_page_error is not None:
            outcome.add_error(first_page_error)
            self.gap_recorder.record(
                source_domain=self.source.domain,
                gap_type='price_gap',
                details=first_page_error,
                company_symbol=company_symbol,
                reference_url=base_url,
            )
            return [], outcome

        if first_payload is None:
            return [], outcome

        last_page = parse_richbourse_last_page(first_payload) if first_page_number == 1 else 1
        if first_page_records:
            outcome.records_seen += len(first_page_records)
            for record in first_page_records:
                if start_date <= record.trade_date <= end_date and record.trade_date not in records_by_date:
                    records_by_date[record.trade_date] = record
            oldest_trade_date = min(record.trade_date for record in first_page_records)
            if oldest_trade_date < start_date:
                records = [records_by_date[trade_date] for trade_date in sorted(records_by_date)]
                outcome.records_written = len(records)
                return records, outcome

        stop_pagination = not first_page_records
        next_page = 2
        while not stop_pagination and next_page <= last_page:
            chunk_end = min(last_page, next_page + self.page_batch_size - 1)
            chunk_results = await asyncio.gather(
                *(
                    self._load_price_page(
                        url=f'{base_url}?page={page}',
                        page=page,
                        company_symbol=company_symbol,
                    )
                    for page in range(next_page, chunk_end + 1)
                )
            )

            for page_number, payload, page_records, artifact, error_message in sorted(chunk_results, key=lambda item: item[0]):
                if artifact is not None:
                    outcome.artifacts.append(artifact)

                if error_message is not None:
                    outcome.add_warning(error_message)
                    stop_pagination = True
                    break

                if payload is None or not page_records:
                    stop_pagination = True
                    break

                outcome.records_seen += len(page_records)
                for record in page_records:
                    if start_date <= record.trade_date <= end_date and record.trade_date not in records_by_date:
                        records_by_date[record.trade_date] = record

                oldest_trade_date = min(record.trade_date for record in page_records)
                if oldest_trade_date < start_date:
                    stop_pagination = True
                    break

            next_page = chunk_end + 1

        records = [records_by_date[trade_date] for trade_date in sorted(records_by_date)]
        outcome.records_written = len(records)
        return records, outcome


class DocumentCollector:
    def __init__(self, http_client: IngestionHTTPClient, raw_store: RawPayloadStore, gap_recorder: GapRecorder) -> None:
        self.http_client = http_client
        self.raw_store = raw_store
        self.gap_recorder = gap_recorder
        self._africabourse_bulletin_cache: dict[str, list[DocumentRecord]] = {}
        self._pdf_text_cache: dict[str, str] = {}

    def _load_cached_payload(self, metadata: dict[str, str]) -> str:
        return Path(metadata['payload_path']).read_text(encoding='utf-8', errors='replace')

    def _document_identity(self, document: DocumentRecord) -> tuple[str, str, str | None, str | None]:
        return (document.document_url, document.title, document.company_symbol, document.document_type)

    def _resolve_africabourse_request(self, index_url: str) -> tuple[str, dict[str, str] | None]:
        parsed = urlsplit(index_url)
        if parsed.netloc != 'www.africabourse.com':
            return index_url, None
        if parsed.path.rstrip('/') != '/nos_publication':
            return index_url, None

        params = dict(parse_qsl(parsed.query, keep_blank_values=False))
        pubid = params.get('pubid')
        if not pubid:
            return index_url, None
        return 'https://www.africabourse.com/getresource', {'pubid': pubid, 'locale': params.get('locale', 'fr')}

    async def _discover_issuer_feed_documents(
        self,
        *,
        index_url: str,
        payload: str,
        company_symbol: str | None,
        document_type: str,
        classification: str,
        confidence: float,
        outcome: IngestionOutcome,
    ) -> list[DocumentRecord]:
        request = _extract_issuer_feed_request(index_url, payload)
        if request is None:
            return []

        request_url, request_data = request
        request_body = urlencode(request_data)
        source = get_source('emitteurs')
        cached = self.raw_store.lookup(request_url, request_method='POST', request_body=request_body)
        if cached:
            outcome.artifacts.append(cached)
            feed_payload = self._load_cached_payload(cached)
        else:
            fetch_result = await self.http_client.fetch(
                url=request_url,
                source=source,
                method='POST',
                data=request_data,
                headers={'X-Requested-With': 'XMLHttpRequest'},
            )
            metadata = self.raw_store.persist(
                source=source,
                fetch_result=fetch_result,
                parser_name='issuer_document_feed',
                classification=source.classification,
                confidence=source.trust_score,
            )
            outcome.artifacts.append(metadata)
            if not fetch_result.ok:
                outcome.add_warning(f'Issuer document feed resolution failed: {request_url}')
                return []
            feed_payload = fetch_result.body.decode('utf-8', errors='replace')

        return parse_generated_jsp_pdf_feed(
            feed_payload,
            base_url=index_url,
            source_domain=source.domain,
            company_symbol=company_symbol,
            document_type=document_type,
            classification=classification,
            confidence=confidence,
        )


    def _parse_documents(
        self,
        *,
        source_domain: str,
        index_url: str,
        payload: str,
        company_symbol: str | None,
        document_type: str,
        classification: str,
        confidence: float,
    ) -> list[DocumentRecord]:
        if source_domain == 'africabourse.com':
            if 'bulletins-officiels-de-la-cote' in index_url:
                return parse_africabourse_bulletins_officiels(
                    payload,
                    base_url=index_url,
                    company_symbol=None,
                    document_type=document_type,
                    classification=classification,
                    confidence=confidence,
                )
            return parse_africabourse_publication_cards(
                payload,
                base_url='https://www.africabourse.com/nos_publication/',
                company_symbol=None,
                document_type=document_type,
                classification=classification,
                confidence=confidence,
            )

        return parse_document_links(
            payload,
            source_domain=source_domain,
            base_url=index_url,
            company_symbol=company_symbol,
            document_type=document_type,
            classification=classification,
            confidence=confidence,
        )

    async def _fetch_document_payload(
        self,
        *,
        source_domain: str,
        document_url: str,
        parser_name: str,
        outcome: IngestionOutcome,
        force_refresh: bool = False,
    ) -> dict[str, str] | None:
        source = get_source(source_domain)
        cached = None if force_refresh else self.raw_store.lookup(document_url)
        if cached:
            outcome.artifacts.append(cached)
            return cached

        fetch_result = await self.http_client.fetch(url=document_url, source=source)
        metadata = self.raw_store.persist(
            source=source,
            fetch_result=fetch_result,
            parser_name=parser_name,
            classification=source.classification,
            confidence=source.trust_score,
        )
        outcome.artifacts.append(metadata)
        if not fetch_result.ok:
            outcome.add_warning(f'{source.display_name} document fetch failed: {document_url}')
            return None
        return metadata

    def _extract_pdf_text(self, payload_path: str) -> str:
        cached = self._pdf_text_cache.get(payload_path)
        if cached is not None:
            return cached

        try:
            completed = subprocess.run(
                ['pdftotext', '-layout', payload_path, '-'],
                check=True,
                capture_output=True,
                text=True,
            )
        except (FileNotFoundError, subprocess.CalledProcessError):
            self._pdf_text_cache[payload_path] = ''
            return ''

        text = completed.stdout.strip()
        self._pdf_text_cache[payload_path] = text
        return text

    def _prefilter_africabourse_bulletins(
        self,
        documents: list[DocumentRecord],
        *,
        target_year: int | None,
        anchor_dates: set[date] | None,
    ) -> list[DocumentRecord]:
        if target_year is None:
            return documents

        if anchor_dates:
            anchored = [
                document
                for document in documents
                if document.document_date is not None
                and any(abs((document.document_date - anchor_date).days) <= 3 for anchor_date in anchor_dates)
            ]
            if anchored:
                return anchored

        return [
            document
            for document in documents
            if document.document_date is not None
            and (
                document.document_date.year == target_year
                or (document.document_date.year == target_year + 1 and document.document_date.month <= 7)
            )
        ]

    async def _resolve_richbourse_document(
        self,
        *,
        source_domain: str,
        document: DocumentRecord,
        outcome: IngestionOutcome,
        force_refresh: bool = False,
    ) -> DocumentRecord:
        if source_domain != 'richbourse.com' or '/common/actualite/details/' not in document.document_url:
            return document

        source = get_source(source_domain)
        cached = None if force_refresh else self.raw_store.lookup(document.document_url)
        if cached:
            outcome.artifacts.append(cached)
            content_type = cached.get('content_type') or ''
            response_url = cached.get('response_url') or document.document_url
        else:
            fetch_result = await self.http_client.fetch(url=document.document_url, source=source)
            metadata = self.raw_store.persist(
                source=source,
                fetch_result=fetch_result,
                parser_name='richbourse_document_resolver',
                classification=source.classification,
                confidence=source.trust_score,
            )
            outcome.artifacts.append(metadata)
            if not fetch_result.ok:
                outcome.add_warning(f'RichBourse detail resolution failed: {document.document_url}')
                return document
            content_type = fetch_result.headers.get('content-type') or ''
            response_url = fetch_result.response_url or document.document_url

        if 'pdf' not in content_type.lower() and not response_url.lower().endswith('.pdf') and '/afficher-fichier/' not in response_url:
            return document

        return DocumentRecord(
            source_domain=document.source_domain,
            document_url=response_url,
            title=document.title,
            document_type=document.document_type,
            company_symbol=document.company_symbol,
            document_date=document.document_date,
            discovered_from_url=document.discovered_from_url,
            classification=document.classification,
            confidence=document.confidence,
            mime_type='application/pdf',
        )

    async def _resolve_issuer_document(
        self,
        *,
        source_domain: str,
        document: DocumentRecord,
        outcome: IngestionOutcome,
        force_refresh: bool = False,
    ) -> list[DocumentRecord]:
        if source_domain != 'emitteurs' or document.mime_type == 'application/pdf':
            return [document]

        source = get_source(source_domain)
        cached = None if force_refresh else self.raw_store.lookup(document.document_url)
        if cached:
            outcome.artifacts.append(cached)
            payload = self._load_cached_payload(cached)
            content_type = cached.get('content_type') or ''
            response_url = cached.get('response_url') or document.document_url
        else:
            fetch_result = await self.http_client.fetch(url=document.document_url, source=source)
            metadata = self.raw_store.persist(
                source=source,
                fetch_result=fetch_result,
                parser_name='issuer_document_resolver',
                classification=source.classification,
                confidence=source.trust_score,
            )
            outcome.artifacts.append(metadata)
            if not fetch_result.ok:
                outcome.add_warning(f'Issuer document resolution failed: {document.document_url}')
                return [document]
            payload = fetch_result.body.decode('utf-8', errors='replace')
            content_type = fetch_result.headers.get('content-type') or ''
            response_url = fetch_result.response_url or document.document_url

        if 'pdf' in content_type.lower() or response_url.lower().endswith('.pdf'):
            return [
                DocumentRecord(
                    source_domain=document.source_domain,
                    document_url=response_url,
                    title=document.title,
                    document_type=document.document_type,
                    company_symbol=document.company_symbol,
                    document_date=document.document_date,
                    discovered_from_url=document.discovered_from_url,
                    classification=document.classification,
                    confidence=document.confidence,
                    mime_type='application/pdf',
                )
            ]

        resolved = parse_document_links(
            payload,
            source_domain=source_domain,
            base_url=response_url,
            company_symbol=document.company_symbol,
            document_type=document.document_type,
            classification=document.classification,
            confidence=document.confidence,
        )
        pdf_documents = [candidate for candidate in resolved if candidate.mime_type == 'application/pdf']
        return pdf_documents or [document]

    async def _resolve_africabourse_document(
        self,
        *,
        source_domain: str,
        document: DocumentRecord,
        outcome: IngestionOutcome,
        company_symbol: str | None = None,
        force_refresh: bool = False,
    ) -> list[DocumentRecord]:
        should_expand_bulletin = document.title.upper().startswith('BOC ')
        should_classify_issuer_pdf = company_symbol is not None and document.document_type == 'secondary_issuer_publication'
        if source_domain != 'africabourse.com' or document.mime_type != 'application/pdf' or (not should_expand_bulletin and not should_classify_issuer_pdf):
            return [document]

        cached_records = self._africabourse_bulletin_cache.get(document.document_url)
        if cached_records is not None and not force_refresh:
            return cached_records or [document]

        metadata = await self._fetch_document_payload(
            source_domain=source_domain,
            document_url=document.document_url,
            parser_name='africabourse_pdf_classifier',
            outcome=outcome,
        )
        if metadata is None:
            self._africabourse_bulletin_cache[document.document_url] = []
            return [document]

        text = self._extract_pdf_text(metadata['payload_path'])
        if not text:
            self._africabourse_bulletin_cache[document.document_url] = []
            return [document]

        bulletin_candidates = [
            _assign_company_symbol_from_title(candidate)
            for candidate in parse_africabourse_bulletin_pdf_text(
                text,
                document_url=document.document_url,
                document_date=document.document_date,
                discovered_from_url=document.discovered_from_url,
                classification=document.classification,
                confidence=document.confidence,
            )
        ]

        if should_expand_bulletin:
            resolved = bulletin_candidates
            self._africabourse_bulletin_cache[document.document_url] = resolved
            return resolved or [_assign_company_symbol(document)]

        if should_classify_issuer_pdf and bulletin_candidates:
            self._africabourse_bulletin_cache[document.document_url] = bulletin_candidates
            return bulletin_candidates

        resolved_document = _classify_africabourse_pdf_document(document, pdf_text=text)
        resolved = [resolved_document]
        self._africabourse_bulletin_cache[document.document_url] = resolved
        return resolved

    async def _resolve_documents(
        self,
        *,
        source_domain: str,
        documents: list[DocumentRecord],
        outcome: IngestionOutcome,
        company_symbol: str | None = None,
        force_refresh: bool = False,
    ) -> list[DocumentRecord]:
        resolved: list[DocumentRecord] = []
        seen_documents: set[tuple[str, str, str | None, str | None]] = set()
        for document in documents:
            candidates: list[DocumentRecord]
            if source_domain == 'richbourse.com':
                candidates = [
                    await self._resolve_richbourse_document(
                        source_domain=source_domain,
                        document=document,
                        outcome=outcome,
                        force_refresh=force_refresh,
                    )
                ]
            elif source_domain == 'africabourse.com':
                candidates = await self._resolve_africabourse_document(
                    source_domain=source_domain,
                    document=document,
                    outcome=outcome,
                    company_symbol=company_symbol,
                    force_refresh=force_refresh,
                )
            elif source_domain == 'emitteurs':
                candidates = await self._resolve_issuer_document(
                    source_domain=source_domain,
                    document=document,
                    outcome=outcome,
                    force_refresh=force_refresh,
                )
            else:
                candidates = [document]

            for candidate in candidates:
                identity = self._document_identity(candidate)
                if identity in seen_documents:
                    continue
                seen_documents.add(identity)
                resolved.append(candidate)
        return resolved

    async def discover_pdf_documents(
        self,
        *,
        source_domain: str,
        index_url: str,
        company_symbol: str | None,
        document_type: str,
        target_year: int | None = None,
        anchor_dates: set[date] | None = None,
        force_refresh: bool = False,
    ) -> tuple[list[DocumentRecord], IngestionOutcome]:
        source = get_source(source_domain)
        outcome = IngestionOutcome(source_domain=source.domain, run_type='document_discovery')

        request_url, request_data = self._resolve_africabourse_request(index_url)
        request_method = 'POST' if request_data is not None else 'GET'
        request_body = ''
        if request_data is not None:
            request_body = urlencode(request_data)

        bulletin_post_filter = source.domain == 'africabourse.com' and 'bulletins-officiels-de-la-cote' in index_url

        cached = None if force_refresh else self.raw_store.lookup(request_url, request_method=request_method, request_body=request_body)
        if cached:
            payload = self._load_cached_payload(cached)
            documents = self._parse_documents(
                source_domain=source.domain,
                index_url=index_url,
                payload=payload,
                company_symbol=company_symbol,
                document_type=document_type,
                classification=source.classification,
                confidence=source.trust_score,
            )
            if source.domain == 'emitteurs':
                documents.extend(
                    await self._discover_issuer_feed_documents(
                        index_url=index_url,
                        payload=payload,
                        company_symbol=company_symbol,
                        document_type=document_type,
                        classification=source.classification,
                        confidence=source.trust_score,
                        outcome=outcome,
                    )
                )
            if bulletin_post_filter:
                documents = self._prefilter_africabourse_bulletins(
                    documents,
                    target_year=target_year,
                    anchor_dates=anchor_dates,
                )
            else:
                documents = _filter_documents_by_target_year(documents, target_year)
            documents = await self._resolve_documents(
                source_domain=source.domain,
                documents=documents,
                outcome=outcome,
                company_symbol=company_symbol,
                force_refresh=force_refresh,
            )
            if bulletin_post_filter:
                documents = _filter_documents_by_target_year(documents, target_year, anchor_dates=anchor_dates)
            if source.domain == 'africabourse.com' and company_symbol is not None:
                documents = _filter_documents_for_company(documents, company_symbol)
            outcome.records_seen = len(documents)
            outcome.records_written = len(documents)
            outcome.artifacts.append(cached)
            return documents, outcome

        fetch_result = await self.http_client.fetch(
            url=request_url,
            source=source,
            method=request_method,
            data=request_data,
            headers={'X-Requested-With': 'XMLHttpRequest'} if request_data is not None else None,
        )
        metadata = self.raw_store.persist(
            source=source,
            fetch_result=fetch_result,
            parser_name=source.parser_name,
            classification=source.classification,
            confidence=source.trust_score,
        )
        outcome.artifacts.append(metadata)

        if not fetch_result.ok:
            message = f'Document index fetch failed: {fetch_result.error_message or fetch_result.status_code}'
            outcome.add_error(message)
            self.gap_recorder.record(
                source_domain=source.domain,
                gap_type='document_missing',
                details=message,
                company_symbol=company_symbol,
                reference_url=index_url,
            )
            return [], outcome

        payload = fetch_result.body.decode('utf-8', errors='replace')
        documents = self._parse_documents(
            source_domain=source.domain,
            index_url=index_url,
            payload=payload,
            company_symbol=company_symbol,
            document_type=document_type,
            classification=source.classification,
            confidence=source.trust_score,
        )
        if source.domain == 'emitteurs':
            documents.extend(
                await self._discover_issuer_feed_documents(
                    index_url=index_url,
                    payload=payload,
                    company_symbol=company_symbol,
                    document_type=document_type,
                    classification=source.classification,
                    confidence=source.trust_score,
                    outcome=outcome,
                )
            )
        if bulletin_post_filter:
            documents = self._prefilter_africabourse_bulletins(
                documents,
                target_year=target_year,
                anchor_dates=anchor_dates,
            )
        else:
            documents = _filter_documents_by_target_year(documents, target_year)
        documents = await self._resolve_documents(
            source_domain=source.domain,
            documents=documents,
            outcome=outcome,
            company_symbol=company_symbol,
            force_refresh=force_refresh,
        )
        if bulletin_post_filter:
            documents = _filter_documents_by_target_year(documents, target_year, anchor_dates=anchor_dates)
        if source.domain == 'africabourse.com' and company_symbol is not None:
            documents = _filter_documents_for_company(documents, company_symbol)

        if not documents:
            self.gap_recorder.record(
                source_domain=source.domain,
                gap_type='document_missing',
                details='No PDF links discovered',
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
        outcome = IngestionOutcome(source_domain=source.domain, run_type='rss_news')

        cached = self.raw_store.lookup(feed_url)
        if cached:
            payload = Path(cached['payload_path']).read_text(encoding='utf-8', errors='replace')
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
            outcome.add_error(f'RSS fetch failed: {fetch_result.error_message or fetch_result.status_code}')
            return [], outcome

        items = parse_rss_feed(fetch_result.body.decode('utf-8', errors='replace'), source_domain=source.domain)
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
                document_type='web_discovery',
                company_symbol=company_symbol,
                classification='official',
                confidence=0.65,
            )
        )

    logger.info('web_discovery_candidates', count=len(documents), company_symbol=company_symbol)
    return documents
