from __future__ import annotations

import csv
import io
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from html.parser import HTMLParser
from urllib.parse import urljoin

from app.ingestion.types import DocumentRecord, PriceRecord


def _clean_number(value: str) -> Decimal:
    cleaned = value.strip().replace(" ", "").replace("\u00a0", "")
    cleaned = cleaned.replace(",", ".")
    return Decimal(cleaned)


class _LinkExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self._current_href: str | None = None
        self._current_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "a":
            return
        attributes = {key: value for key, value in attrs}
        self._current_href = attributes.get("href")
        self._current_text = []

    def handle_data(self, data: str) -> None:
        if self._current_href is not None:
            self._current_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() != "a" or self._current_href is None:
            return
        text = " ".join(part.strip() for part in self._current_text if part.strip()).strip()
        self.links.append((self._current_href, text))
        self._current_href = None
        self._current_text = []


def parse_brvm_prices_csv(payload: str, symbol: str, source_domain: str = "brvm.org") -> list[PriceRecord]:
    reader = csv.DictReader(io.StringIO(payload))
    records: list[PriceRecord] = []

    for row in reader:
        trade_date = datetime.strptime(row["date"].strip(), "%Y-%m-%d").date()
        records.append(
            PriceRecord(
                symbol=symbol,
                trade_date=trade_date,
                open_price=_clean_number(row["open"]),
                high_price=_clean_number(row["high"]),
                low_price=_clean_number(row["low"]),
                close_price=_clean_number(row["close"]),
                volume=int(row["volume"]) if row.get("volume") not in {None, ""} else None,
                value_traded=_clean_number(row["value_traded"]) if row.get("value_traded") not in {None, ""} else None,
                source_domain=source_domain,
            )
        )

    return records


def parse_sikafinance_prices_html(payload: str, symbol: str, source_domain: str = "sikafinance.com") -> list[PriceRecord]:
    pattern = re.compile(
        r"<tr>\s*"
        r"<td>(?P<date>[^<]+)</td>\s*"
        r"<td>(?P<open>[^<]+)</td>\s*"
        r"<td>(?P<high>[^<]+)</td>\s*"
        r"<td>(?P<low>[^<]+)</td>\s*"
        r"<td>(?P<close>[^<]+)</td>\s*"
        r"<td>(?P<volume>[^<]*)</td>\s*"
        r"</tr>",
        flags=re.IGNORECASE,
    )

    records: list[PriceRecord] = []
    for match in pattern.finditer(payload):
        value = match.groupdict()
        trade_date = datetime.strptime(value["date"].strip(), "%d/%m/%Y").date()
        records.append(
            PriceRecord(
                symbol=symbol,
                trade_date=trade_date,
                open_price=_clean_number(value["open"]),
                high_price=_clean_number(value["high"]),
                low_price=_clean_number(value["low"]),
                close_price=_clean_number(value["close"]),
                volume=int(value["volume"].replace(" ", "")) if value["volume"].strip() else None,
                value_traded=None,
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
    document_type: str = "publication",
) -> list[DocumentRecord]:
    extractor = _LinkExtractor()
    extractor.feed(payload)

    documents: list[DocumentRecord] = []
    for href, text in extractor.links:
        absolute_url = urljoin(base_url, href)
        if not absolute_url.lower().endswith(".pdf"):
            continue
        documents.append(
            DocumentRecord(
                source_domain=source_domain,
                document_url=absolute_url,
                title=text or absolute_url.rsplit("/", 1)[-1],
                document_type=document_type,
                company_symbol=company_symbol,
                discovered_from_url=base_url,
            )
        )

    return documents


def parse_rss_feed(payload: str, *, source_domain: str) -> list[DocumentRecord]:
    root = ET.fromstring(payload)
    items = root.findall(".//item")

    results: list[DocumentRecord] = []
    for item in items:
        title = (item.findtext("title") or "").strip() or "news"
        link = (item.findtext("link") or "").strip()
        if not link:
            continue
        results.append(
            DocumentRecord(
                source_domain=source_domain,
                document_url=link,
                title=title,
                document_type="news",
                classification="news",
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
        symbol_raw = (row.get("symbol") or "").strip().upper()
        company_raw = (row.get("company_name") or "").strip()
        if not symbol_raw or not company_raw:
            continue
        entries.append(
            UniverseEntry(
                symbol=symbol_raw,
                company_name=company_raw,
                sector=(row.get("sector") or "").strip() or None,
            )
        )

    return entries
