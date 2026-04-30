from __future__ import annotations

import csv
import json
import io
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

from app.ingestion.types import DocumentRecord, PriceRecord



def _clean_number(value: str) -> Decimal:
    cleaned = unescape(value).strip().replace(' ', '').replace('\u00a0', '')
    cleaned = cleaned.replace('%', '').replace(',', '.')
    return Decimal(cleaned)



def _clean_html_text(value: str) -> str:
    text = re.sub(r'<[^>]+>', ' ', value)
    text = unescape(text).replace('\u00a0', ' ')
    return re.sub(r'\s+', ' ', text).strip()


class _LinkExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self._current_href: str | None = None
        self._current_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != 'a':
            return
        attributes = {key: value for key, value in attrs}
        self._current_href = attributes.get('href')
        self._current_text = []

    def handle_data(self, data: str) -> None:
        if self._current_href is not None:
            self._current_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() != 'a' or self._current_href is None:
            return
        text = ' '.join(part.strip() for part in self._current_text if part.strip()).strip()
        self.links.append((self._current_href, text))
        self._current_href = None
        self._current_text = []



def _extract_table_rows(payload: str) -> list[str]:
    return re.findall(r'<tr[^>]*>(.*?)</tr>', payload, flags=re.IGNORECASE | re.DOTALL)



def _extract_table_cells(row_html: str) -> list[str]:
    return [_clean_html_text(cell) for cell in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', row_html, flags=re.IGNORECASE | re.DOTALL)]



def _looks_like_pdf_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.path.lower().endswith('.pdf')



def _looks_like_resolvable_document_url(*, source_domain: str, url: str) -> bool:
    if _looks_like_pdf_url(url):
        return True

    parsed = urlparse(url)
    normalized_path = parsed.path.lower()
    if source_domain == 'richbourse.com' and '/common/actualite/details/' in normalized_path:
        return True
    if source_domain == 'emitteurs' and (
        normalized_path.startswith('/ebook/') or '/api/wedia/dam/variation/' in normalized_path
    ):
        return True
    return False



def _extract_html_title(payload: str) -> str | None:
    match = re.search(r'<title[^>]*>(.*?)</title>', payload, flags=re.IGNORECASE | re.DOTALL)
    if not match:
        return None
    title = _clean_html_text(match.group(1))
    return title or None



def _infer_document_date(*values: str | None) -> date | None:
    joined = ' '.join(value for value in values if value)

    for pattern, fmt in (
        (r'(?P<date>\d{2}/\d{2}/\d{4})', '%d/%m/%Y'),
        (r'(?P<date>\d{2}-\d{2}-\d{4})', '%d-%m-%Y'),
        (r'(?P<date>\d{2}\s+\d{2}\s+\d{4})', '%d %m %Y'),
        (r'(?P<date>\d{4}-\d{2}-\d{2})', '%Y-%m-%d'),
    ):
        match = re.search(pattern, joined)
        if match:
            return datetime.strptime(match.group('date'), fmt).date()
    return None



def _normalize_embedded_url(raw_url: str) -> str:
    return unescape(raw_url).replace('\\/', '/').strip()



def _resolve_embedded_document_url(*, base_url: str, embedded_url: str) -> str:
    normalized = _normalize_embedded_url(embedded_url)
    parsed_base = urlparse(base_url)
    if normalized.startswith('docs/') and '/ebook/' in parsed_base.path.lower() and not parsed_base.path.endswith('/'):
        return f'{base_url.rstrip("/")}/{normalized}'
    return urljoin(base_url, normalized)



def _extract_embedded_pdf_urls(payload: str) -> list[str]:
    patterns = (
        r"PDFFile\s*:\s*['\"](?P<url>[^'\"]+?\.pdf(?:\?[^'\"]*)?)['\"]",
        r"(?:guid|pdfUrl)\s*[:=]\s*['\"](?P<url>https?://[^'\"]+?\.pdf(?:\?[^'\"]*)?)['\"]",
        r'(?P<url>https?:\\/\\/[^"\']+?\.pdf(?:\\?[^"\']*)?)',
        r'(?P<url>https?://[^"\'\s<>]+?\.pdf(?:\?[^"\'\s<>]*)?)',
    )

    seen: set[str] = set()
    urls: list[str] = []
    for pattern in patterns:
        for match in re.finditer(pattern, payload, flags=re.IGNORECASE):
            candidate = _normalize_embedded_url(match.group('url'))
            if candidate in seen:
                continue
            seen.add(candidate)
            urls.append(candidate)
    return urls



def parse_brvm_prices_csv(payload: str, symbol: str, source_domain: str = 'brvm.org') -> list[PriceRecord]:
    reader = csv.DictReader(io.StringIO(payload))
    records: list[PriceRecord] = []

    for row in reader:
        trade_date = datetime.strptime(row['date'].strip(), '%Y-%m-%d').date()
        records.append(
            PriceRecord(
                symbol=symbol,
                trade_date=trade_date,
                open_price=_clean_number(row['open']),
                high_price=_clean_number(row['high']),
                low_price=_clean_number(row['low']),
                close_price=_clean_number(row['close']),
                volume=int(row['volume']) if row.get('volume') not in {None, ''} else None,
                value_traded=_clean_number(row['value_traded']) if row.get('value_traded') not in {None, ''} else None,
                source_domain=source_domain,
            )
        )

    return records



def parse_sikafinance_prices_html(payload: str, symbol: str, source_domain: str = 'sikafinance.com') -> list[PriceRecord]:
    records: list[PriceRecord] = []
    for row_html in _extract_table_rows(payload):
        cells = _extract_table_cells(row_html)
        if len(cells) < 8 or not re.fullmatch(r'\d{2}/\d{2}/\d{4}', cells[0]):
            continue

        records.append(
            PriceRecord(
                symbol=symbol,
                trade_date=datetime.strptime(cells[0], '%d/%m/%Y').date(),
                close_price=_clean_number(cells[1]),
                low_price=_clean_number(cells[2]),
                high_price=_clean_number(cells[3]),
                open_price=_clean_number(cells[4]),
                volume=int(cells[5].replace(' ', '')) if cells[5] else None,
                value_traded=_clean_number(cells[6]) if cells[6] else None,
                source_domain=source_domain,
            )
        )

    return records



def parse_richbourse_last_page(payload: str) -> int:
    pages = [int(value) for value in re.findall(r'[?&]page=(\d+)', payload, flags=re.IGNORECASE)]
    return max(pages) if pages else 1



def parse_richbourse_prices_html(payload: str, symbol: str, source_domain: str = 'richbourse.com') -> list[PriceRecord]:
    records: list[PriceRecord] = []
    for row_html in _extract_table_rows(payload):
        cells = _extract_table_cells(row_html)
        if len(cells) < 7 or not re.fullmatch(r'\d{2}/\d{2}/\d{4}', cells[0]):
            continue

        close_text = cells[5] if cells[5] not in {'', '-'} else cells[3]
        volume_text = cells[6] if cells[6] not in {'', '-'} else cells[4]
        if close_text in {'', '-'}:
            continue

        close_price = _clean_number(close_text)
        records.append(
            PriceRecord(
                symbol=symbol,
                trade_date=datetime.strptime(cells[0], '%d/%m/%Y').date(),
                open_price=close_price,
                high_price=close_price,
                low_price=close_price,
                close_price=close_price,
                volume=int(volume_text.replace(' ', '')) if volume_text not in {'', '-'} else None,
                value_traded=_clean_number(cells[2]) if cells[2] not in {'', '-'} else None,
                source_domain=source_domain,
            )
        )

    return records



def parse_document_links(
    payload: str,
    *,
    source_domain: str,
    base_url: str,
    company_symbol: str | None = None,
    document_type: str = 'publication',
    classification: str = 'official',
    confidence: float = 0.5,
) -> list[DocumentRecord]:
    extractor = _LinkExtractor()
    extractor.feed(payload)

    documents_by_url: dict[str, DocumentRecord] = {}
    html_title = _extract_html_title(payload)
    generic_anchor_titles = {'', 'telecharger', 'download', 'voir les details', 'voir les détails'}

    for href, text in extractor.links:
        absolute_url = urljoin(base_url, _normalize_embedded_url(href))
        if not _looks_like_resolvable_document_url(source_domain=source_domain, url=absolute_url):
            continue

        cleaned_text = _clean_html_text(text)
        if cleaned_text.lower() in generic_anchor_titles:
            cleaned_text = ''
        title = cleaned_text or html_title or absolute_url.rsplit('/', 1)[-1]
        documents_by_url.setdefault(
            absolute_url,
            DocumentRecord(
                source_domain=source_domain,
                document_url=absolute_url,
                title=title,
                document_type=document_type,
                company_symbol=company_symbol,
                document_date=_infer_document_date(title, absolute_url, base_url),
                discovered_from_url=base_url,
                classification=classification,
                confidence=confidence,
                mime_type='application/pdf' if _looks_like_pdf_url(absolute_url) else None,
            ),
        )

    for embedded_url in _extract_embedded_pdf_urls(payload):
        absolute_url = _resolve_embedded_document_url(base_url=base_url, embedded_url=embedded_url)
        if not _looks_like_pdf_url(absolute_url):
            continue
        title = html_title or absolute_url.rsplit('/', 1)[-1]
        documents_by_url.setdefault(
            absolute_url,
            DocumentRecord(
                source_domain=source_domain,
                document_url=absolute_url,
                title=title,
                document_type=document_type,
                company_symbol=company_symbol,
                document_date=_infer_document_date(title, absolute_url, base_url),
                discovered_from_url=base_url,
                classification=classification,
                confidence=confidence,
                mime_type='application/pdf',
            ),
        )

    return list(documents_by_url.values())


def parse_generated_jsp_pdf_feed(
    payload: str,
    *,
    base_url: str,
    source_domain: str = 'emitteurs',
    company_symbol: str | None = None,
    document_type: str = 'issuer_site_publication',
    classification: str = 'official',
    confidence: float = 0.5,
) -> list[DocumentRecord]:
    try:
        parsed = json.loads(payload)
    except ValueError:
        return []

    catalog = parsed.get('result_qry_content_catalog')
    if not isinstance(catalog, dict):
        return []

    serialized_rows: list[str] = []
    rows = catalog.get('data')
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, list) and len(row) >= 8 and isinstance(row[7], str):
                serialized_rows.append(row[7])

    content_data = catalog.get('CONTENT_DATA')
    if isinstance(content_data, str):
        serialized_rows.append(content_data)

    documents_by_url: dict[str, DocumentRecord] = {}
    for raw_row in serialized_rows:
        try:
            row_payload = json.loads(raw_row)
        except ValueError:
            continue

        global_information = row_payload.get('global_information')
        if not isinstance(global_information, list):
            continue

        for item in global_information:
            if not isinstance(item, dict):
                continue

            pdf_values = item.get('pdf_url')
            if not isinstance(pdf_values, list) or not pdf_values or not pdf_values[0]:
                continue

            absolute_url = urljoin(base_url, str(pdf_values[0]).strip())
            if not _looks_like_pdf_url(absolute_url):
                continue

            title_values = item.get('document_name')
            title = str(title_values[0]).strip() if isinstance(title_values, list) and title_values else ''

            date_values: list[str] = []
            raw_dates = item.get('date2')
            if isinstance(raw_dates, list) and raw_dates:
                first = raw_dates[0]
                if isinstance(first, list):
                    date_values.extend(str(value) for value in first if value)
                elif first:
                    date_values.append(str(first))

            documents_by_url.setdefault(
                absolute_url,
                DocumentRecord(
                    source_domain=source_domain,
                    document_url=absolute_url,
                    title=title or absolute_url.rsplit('/', 1)[-1],
                    document_type=document_type,
                    company_symbol=company_symbol,
                    document_date=_infer_document_date(title, absolute_url, base_url, *date_values),
                    discovered_from_url=base_url,
                    classification=classification,
                    confidence=confidence,
                    mime_type='application/pdf',
                ),
            )

    return list(documents_by_url.values())


def parse_africabourse_bulletins_officiels(
    payload: str,
    *,
    base_url: str,
    company_symbol: str | None = None,
    document_type: str = 'secondary_bulletin',
    classification: str = 'secondary',
    confidence: float = 0.5,
) -> list[DocumentRecord]:
    documents_by_url: dict[str, DocumentRecord] = {}

    for row_html in _extract_table_rows(payload):
        cells = _extract_table_cells(row_html)
        if not cells:
            continue

        title = cells[0]
        if not title.upper().startswith('BOC '):
            continue

        extractor = _LinkExtractor()
        extractor.feed(row_html)
        for href, _ in extractor.links:
            absolute_url = urljoin(base_url, _normalize_embedded_url(href))
            if not _looks_like_pdf_url(absolute_url):
                continue

            documents_by_url.setdefault(
                absolute_url,
                DocumentRecord(
                    source_domain='africabourse.com',
                    document_url=absolute_url,
                    title=title,
                    document_type=document_type,
                    company_symbol=company_symbol,
                    document_date=_infer_document_date(title),
                    discovered_from_url=base_url,
                    classification=classification,
                    confidence=confidence,
                    mime_type='application/pdf',
                ),
            )

    return list(documents_by_url.values())


def parse_africabourse_publication_cards(
    payload: str,
    *,
    base_url: str,
    company_symbol: str | None = None,
    document_type: str = 'secondary_publication',
    classification: str = 'secondary',
    confidence: float = 0.5,
) -> list[DocumentRecord]:
    sections = re.split(r'<div\s+class="row\s+pt-2">', payload, flags=re.IGNORECASE)
    documents_by_url: dict[str, DocumentRecord] = {}

    for section in sections[1:]:
        title_match = re.search(r'<h5[^>]*>(.*?)</h5>', section, flags=re.IGNORECASE | re.DOTALL)
        link_match = re.search(r'<a[^>]+href="([^"]+)"[^>]*>.*?T[ée]l[ée]charger', section, flags=re.IGNORECASE | re.DOTALL)
        if not title_match or not link_match:
            continue

        absolute_url = urljoin(base_url, _normalize_embedded_url(link_match.group(1)))
        if not _looks_like_pdf_url(absolute_url):
            continue

        title = _clean_html_text(title_match.group(1))
        meta_date_match = re.search(r'<i[^>]*fa-clock[^>]*></i>\s*(\d{2}/\d{2}/\d{4})', section, flags=re.IGNORECASE)
        document_date = None
        if meta_date_match:
            document_date = datetime.strptime(meta_date_match.group(1), '%d/%m/%Y').date()
        else:
            document_date = _infer_document_date(title)

        category_match = re.search(r'<i[^>]*fa-folder[^>]*></i>\s*(.*?)\s*</div>', section, flags=re.IGNORECASE | re.DOTALL)
        category = _clean_html_text(category_match.group(1)) if category_match else ''
        resolved_document_type = document_type
        if category.lower() == 'emetteur':
            resolved_document_type = 'secondary_issuer_publication'

        documents_by_url.setdefault(
            absolute_url,
            DocumentRecord(
                source_domain='africabourse.com',
                document_url=absolute_url,
                title=title,
                document_type=resolved_document_type,
                company_symbol=company_symbol,
                document_date=document_date,
                discovered_from_url=base_url,
                classification=classification,
                confidence=confidence,
                mime_type='application/pdf',
            ),
        )

    return list(documents_by_url.values())


_AFRICABOURSE_BULLETIN_ROW_PATTERN = re.compile(
    r"^(?P<entity>[A-Z0-9][A-Z0-9&'’().,/\- ]{1,80}?)\s{2,}(?P<reference>[A-Z0-9./-]{2,})\s{2,}(?P<nature>[^ ].*?)\s{2,}(?P<object>\S.+)$"
)
_AFRICABOURSE_BULLETIN_OPERATION_ROW_PATTERN = re.compile(
    r"^(?P<entity>[A-Z0-9][A-Z0-9&'’().,/\- ]{1,80}?)\s{2,}(?P<object>\S.+)$"
)
_AFRICABOURSE_BULLETIN_SECTIONS = {'COMMUNIQUES', 'AVIS', 'OPERATIONS EN COURS'}
_AFRICABOURSE_BULLETIN_HEADERS = ('EMETTEUR', 'ENTITE', 'ENTITÉ', 'NATURE', 'OBJET', 'OPERATION', 'OPÉRATION')


def _collapse_pdf_text(value: str) -> str:
    return re.sub(r'\s+', ' ', value).strip()


def _looks_like_bulletin_heading(value: str) -> bool:
    collapsed = _collapse_pdf_text(value)
    if not collapsed or len(collapsed) > 48 or len(collapsed) < 15 or re.search(r'\s{2,}', value):
        return False
    letters_only = re.sub(r'[^A-Za-zÀ-ÿ]', '', collapsed)
    return bool(letters_only) and collapsed.upper() == collapsed


def _resolve_africabourse_bulletin_document_type(*, section: str, nature: str, obj: str) -> str:
    combined = f'{section} {nature} {obj}'.lower()
    if 'dividend' in combined or 'dividende' in combined:
        return 'secondary_dividend_notice'
    if 'etat financier' in combined or 'etats financiers' in combined or 'rapport' in combined or 'resultat' in combined:
        return 'secondary_financial_notice'
    return 'secondary_bulletin_notice'


def parse_africabourse_bulletin_pdf_text(
    payload: str,
    *,
    document_url: str,
    document_date: date | None = None,
    discovered_from_url: str | None = None,
    classification: str = 'secondary',
    confidence: float = 0.5,
) -> list[DocumentRecord]:
    documents: list[DocumentRecord] = []
    active_section: str | None = None
    current_row: dict[str, str] | None = None

    def flush_current_row() -> None:
        nonlocal current_row
        if current_row is None:
            return

        entity = _collapse_pdf_text(current_row['entity'])
        nature = _collapse_pdf_text(current_row.get('nature', ''))
        obj = _collapse_pdf_text(current_row.get('object', ''))
        title = _collapse_pdf_text(f"{entity} - {obj or nature}")
        documents.append(
            DocumentRecord(
                source_domain='africabourse.com',
                document_url=document_url,
                title=title,
                document_type=_resolve_africabourse_bulletin_document_type(
                    section=current_row['section'],
                    nature=nature,
                    obj=obj,
                ),
                document_date=document_date,
                discovered_from_url=discovered_from_url,
                classification=classification,
                confidence=confidence,
                mime_type='application/pdf',
            )
        )
        current_row = None

    for raw_line in payload.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if not stripped:
            continue

        collapsed = _collapse_pdf_text(stripped)
        uppercase_collapsed = collapsed.upper()
        if uppercase_collapsed in _AFRICABOURSE_BULLETIN_SECTIONS:
            flush_current_row()
            active_section = uppercase_collapsed
            continue

        if active_section is None:
            continue

        if any(uppercase_collapsed.startswith(header) for header in _AFRICABOURSE_BULLETIN_HEADERS):
            continue

        row_match = _AFRICABOURSE_BULLETIN_ROW_PATTERN.match(stripped)
        if row_match is not None:
            flush_current_row()
            current_row = {
                'section': active_section,
                'entity': row_match.group('entity'),
                'nature': row_match.group('nature'),
                'object': row_match.group('object'),
            }
            continue

        operation_match = None
        if active_section == 'OPERATIONS EN COURS':
            operation_match = _AFRICABOURSE_BULLETIN_OPERATION_ROW_PATTERN.match(stripped)
        if operation_match is not None:
            flush_current_row()
            current_row = {
                'section': active_section,
                'entity': operation_match.group('entity'),
                'nature': 'Operation en cours',
                'object': operation_match.group('object'),
            }
            continue

        if _looks_like_bulletin_heading(stripped):
            flush_current_row()
            active_section = None
            continue

        if current_row is not None and line[:1].isspace():
            current_row['object'] = f"{current_row['object']} {collapsed}"

    flush_current_row()
    return documents



def parse_rss_feed(payload: str, *, source_domain: str) -> list[DocumentRecord]:
    root = ET.fromstring(payload)
    items = root.findall('.//item')

    results: list[DocumentRecord] = []
    for item in items:
        title = (item.findtext('title') or '').strip() or 'news'
        link = (item.findtext('link') or '').strip()
        if not link:
            continue
        results.append(
            DocumentRecord(
                source_domain=source_domain,
                document_url=link,
                title=title,
                document_type='news',
                classification='news',
                confidence=0.5,
            )
        )

    return results


@dataclass(frozen=True)
class UniverseEntry:
    symbol: str
    company_name: str
    sector: str | None = None



def parse_universe_csv(payload: str) -> list[UniverseEntry]:
    reader = csv.DictReader(io.StringIO(payload))
    entries: list[UniverseEntry] = []

    for row in reader:
        symbol_raw = (row.get('symbol') or '').strip().upper()
        company_raw = (row.get('company_name') or '').strip()
        if not symbol_raw or not company_raw:
            continue
        entries.append(
            UniverseEntry(
                symbol=symbol_raw,
                company_name=company_raw,
                sector=(row.get('sector') or '').strip() or None,
            )
        )

    return entries
