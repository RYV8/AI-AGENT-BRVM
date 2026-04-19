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
    classification: str = "official"
    confidence: float = 0.5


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
