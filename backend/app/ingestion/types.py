from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any


@dataclass(frozen=True)
class SourceConfig:
    domain: str
    display_name: str
    tier: str
    source_type: str
    parser_name: str
    priority: int
    enabled: bool
    verify_ssl: bool
    rate_limit_per_minute: int | None
    min_delay_seconds: float
    max_retries: int
    backoff_factor: float
    classification: str
    trust_score: float
    notes: str | None = None


@dataclass
class FetchResult:
    request_url: str
    status_code: int | None
    headers: dict[str, str]
    body: bytes
    error_message: str | None = None
    request_method: str = 'GET'
    request_body: bytes = b''
    response_url: str | None = None
    retrieved_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def ok(self) -> bool:
        return self.status_code is not None and 200 <= self.status_code < 300 and self.error_message is None


@dataclass(frozen=True)
class PriceRecord:
    symbol: str
    trade_date: date
    open_price: Decimal
    high_price: Decimal
    low_price: Decimal
    close_price: Decimal
    volume: int | None
    value_traded: Decimal | None
    source_domain: str


@dataclass(frozen=True)
class DocumentRecord:
    source_domain: str
    document_url: str
    title: str
    document_type: str
    company_symbol: str | None = None
    document_date: date | None = None
    discovered_from_url: str | None = None
    classification: str = 'official'
    confidence: float = 0.5
    mime_type: str | None = None


@dataclass(frozen=True)
class AliasRecord:
    company_symbol: str
    alias_value: str
    normalized_value: str
    alias_type: str = 'name'
    source_domain: str | None = None
    is_active: bool = True
    notes: str | None = None


@dataclass(frozen=True)
class FinancialPeriodRecord:
    company_symbol: str
    fiscal_year: int
    source_domain: str
    period_type: str = 'annual'
    period_label: str | None = None
    period_start: date | None = None
    period_end: date | None = None
    publication_date: date | None = None
    currency: str = 'XOF'
    accounting_standard: str | None = None
    source_document_id: str | None = None
    source_document_url: str | None = None
    source_document_title: str | None = None
    source_document_date: date | None = None
    extraction_method: str | None = None
    coverage_ratio: float | None = None
    quality_flag: str = 'reported'
    metadata_json: dict[str, Any] | None = None


@dataclass(frozen=True)
class FinancialStatementLineRecord:
    company_symbol: str
    fiscal_year: int
    statement_type: str
    line_code: str
    line_label: str
    amount: Decimal
    source_domain: str
    currency: str = 'XOF'
    source_document_id: str | None = None
    source_document_url: str | None = None
    source_document_title: str | None = None
    source_document_date: date | None = None
    quality_flag: str = 'reported'


@dataclass(frozen=True)
class DividendRecord:
    company_symbol: str
    fiscal_year: int
    dividend_per_share: Decimal
    source_domain: str
    dividend_type: str = 'final'
    gross_amount_total: Decimal | None = None
    payout_ratio: float | None = None
    currency: str = 'XOF'
    declaration_date: date | None = None
    ex_date: date | None = None
    record_date: date | None = None
    payment_date: date | None = None
    source_document_id: str | None = None
    source_document_url: str | None = None
    source_document_title: str | None = None
    source_document_date: date | None = None
    quality_flag: str = 'reported'
    notes: str | None = None


@dataclass
class IngestionOutcome:
    source_domain: str
    run_type: str
    records_seen: int = 0
    records_written: int = 0
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    artifacts: list[dict[str, Any]] = field(default_factory=list)

    def add_error(self, message: str) -> None:
        self.errors.append(message)

    def add_warning(self, message: str) -> None:
        self.warnings.append(message)
