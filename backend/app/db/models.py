from __future__ import annotations

import uuid
from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Index,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

EMBEDDING_DIM = 1024

try:
    from pgvector.sqlalchemy import Vector

    def _embedding_column_type():
        return Vector(EMBEDDING_DIM)

except Exception:  # pragma: no cover - fallback for test/runtime without pgvector package

    def _embedding_column_type():
        return JSON


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class SourceRegistry(TimestampMixin, Base):
    __tablename__ = "source_registry"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    domain: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    tier: Mapped[str] = mapped_column(String(32), nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    parser_name: Mapped[str] = mapped_column(String(128), nullable=False, default="generic_parser")
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    verify_ssl: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    rate_limit_per_minute: Mapped[int | None] = mapped_column(Integer, nullable=True)
    min_delay_seconds: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    max_retries: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    backoff_factor: Mapped[float] = mapped_column(Float, nullable=False, default=1.5)
    classification: Mapped[str] = mapped_column(String(32), nullable=False, default="official")
    trust_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    source_metadata: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class MarketCalendar(Base):
    __tablename__ = "market_calendar"

    market_date: Mapped[date] = mapped_column(Date, primary_key=True)
    is_open: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    open_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    close_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="Africa/Abidjan")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class ListedCompany(TimestampMixin, Base):
    __tablename__ = "listed_companies"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    symbol: Mapped[str] = mapped_column(String(24), unique=True, nullable=False)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False)
    isin: Mapped[str | None] = mapped_column(String(32), nullable=True)
    sector: Mapped[str | None] = mapped_column(String(128), nullable=True)
    country: Mapped[str | None] = mapped_column(String(128), nullable=True)
    website_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    investor_relations_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_domain: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    first_listed_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class CompanyAlias(TimestampMixin, Base):
    __tablename__ = "company_aliases"
    __table_args__ = (
        UniqueConstraint("company_symbol", "alias_value", name="uq_company_alias_symbol_value"),
        Index("ix_company_aliases_normalized_value", "normalized_value"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_symbol: Mapped[str] = mapped_column(
        String(24), ForeignKey("listed_companies.symbol", ondelete="CASCADE"), nullable=False
    )
    alias_type: Mapped[str] = mapped_column(String(32), nullable=False, default="name")
    alias_value: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_value: Mapped[str] = mapped_column(String(255), nullable=False)
    source_domain: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class MarketIndex(TimestampMixin, Base):
    __tablename__ = "market_indices"
    __table_args__ = (
        UniqueConstraint("index_code", "snapshot_date", "source_id", name="uq_market_index_code_date_source"),
        Index("ix_market_indices_code_date", "index_code", "snapshot_date"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    index_code: Mapped[str] = mapped_column(String(64), nullable=False)
    index_name: Mapped[str] = mapped_column(String(255), nullable=False)
    snapshot_date: Mapped[date] = mapped_column(Date, nullable=False)
    index_value: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    day_change_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    volume: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="XOF")
    source_id: Mapped[str] = mapped_column(String(36), ForeignKey("source_registry.id", ondelete="RESTRICT"), nullable=False)
    source_payload_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("raw_http_payloads.id", ondelete="SET NULL"), nullable=True
    )
    quality_flag: Mapped[str] = mapped_column(String(32), nullable=False, default="reported")


class IngestionRun(Base):
    __tablename__ = "ingestion_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    source_id: Mapped[str] = mapped_column(String(36), ForeignKey("source_registry.id", ondelete="RESTRICT"), nullable=False)
    run_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="running")
    requested_from_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    requested_to_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    records_seen: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    records_written: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    errors_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class RawHttpPayload(Base):
    __tablename__ = "raw_http_payloads"
    __table_args__ = (UniqueConstraint("request_url", "payload_sha256", name="uq_raw_http_payload_url_sha"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    ingestion_run_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("ingestion_runs.id", ondelete="SET NULL"), nullable=True
    )
    source_id: Mapped[str] = mapped_column(String(36), ForeignKey("source_registry.id", ondelete="RESTRICT"), nullable=False)
    request_method: Mapped[str] = mapped_column(String(8), nullable=False, default="GET")
    request_url: Mapped[str] = mapped_column(Text, nullable=False)
    response_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    response_headers: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    content_type: Mapped[str | None] = mapped_column(String(255), nullable=True)
    content_length: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    payload_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    payload_path: Mapped[str] = mapped_column(Text, nullable=False)
    is_duplicate: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    parser_name: Mapped[str] = mapped_column(String(128), nullable=False)
    source_classification: Mapped[str] = mapped_column(String(32), nullable=False)
    source_confidence: Mapped[float] = mapped_column(Float, nullable=False)
    ssl_verification_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)


class SourceDocument(Base):
    __tablename__ = "source_documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    source_id: Mapped[str] = mapped_column(String(36), ForeignKey("source_registry.id", ondelete="RESTRICT"), nullable=False)
    ingestion_run_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("ingestion_runs.id", ondelete="SET NULL"), nullable=True
    )
    company_symbol: Mapped[str | None] = mapped_column(String(24), nullable=True)
    document_type: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    document_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    document_url: Mapped[str] = mapped_column(Text, nullable=False)
    discovered_from_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    file_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="discovered")
    classification: Mapped[str] = mapped_column(String(32), nullable=False, default="official")
    source_confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    gap_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    last_checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class IngestionGap(Base):
    __tablename__ = "ingestion_gaps"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    source_id: Mapped[str] = mapped_column(String(36), ForeignKey("source_registry.id", ondelete="RESTRICT"), nullable=False)
    company_symbol: Mapped[str | None] = mapped_column(String(24), nullable=True)
    gap_type: Mapped[str] = mapped_column(String(64), nullable=False)
    gap_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reference_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open")
    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class MarketPriceDaily(TimestampMixin, Base):
    __tablename__ = "market_prices_daily"
    __table_args__ = (UniqueConstraint("company_symbol", "trade_date", "source_id", name="uq_price_symbol_date_source"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_symbol: Mapped[str] = mapped_column(String(24), nullable=False)
    trade_date: Mapped[date] = mapped_column(Date, nullable=False)
    open_price: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    high_price: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    low_price: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    close_price: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    volume: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    value_traded: Mapped[Decimal | None] = mapped_column(Numeric(20, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="XOF")
    source_id: Mapped[str] = mapped_column(String(36), ForeignKey("source_registry.id", ondelete="RESTRICT"), nullable=False)
    source_payload_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("raw_http_payloads.id", ondelete="SET NULL"), nullable=True
    )
    quality_flag: Mapped[str] = mapped_column(String(32), nullable=False, default="raw")


class FinancialStatementLine(TimestampMixin, Base):
    __tablename__ = "financial_statement_lines"
    __table_args__ = (
        UniqueConstraint(
            "company_symbol",
            "fiscal_year",
            "statement_type",
            "line_code",
            "source_document_id",
            name="uq_fin_line_company_year_statement_code_doc",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_symbol: Mapped[str] = mapped_column(String(24), nullable=False)
    fiscal_year: Mapped[int] = mapped_column(Integer, nullable=False)
    statement_type: Mapped[str] = mapped_column(String(32), nullable=False)
    line_code: Mapped[str] = mapped_column(String(64), nullable=False)
    line_label: Mapped[str] = mapped_column(String(255), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(22, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="XOF")
    source_id: Mapped[str] = mapped_column(String(36), ForeignKey("source_registry.id", ondelete="RESTRICT"), nullable=False)
    source_document_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("source_documents.id", ondelete="SET NULL"), nullable=True
    )
    quality_flag: Mapped[str] = mapped_column(String(32), nullable=False, default="reported")


class FinancialPeriod(TimestampMixin, Base):
    __tablename__ = "financial_periods"
    __table_args__ = (
        UniqueConstraint(
            "company_symbol",
            "fiscal_year",
            "period_type",
            "source_document_id",
            name="uq_fin_period_symbol_year_type_doc",
        ),
        Index("ix_financial_periods_symbol_end", "company_symbol", "period_end"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_symbol: Mapped[str] = mapped_column(String(24), nullable=False)
    fiscal_year: Mapped[int] = mapped_column(Integer, nullable=False)
    period_type: Mapped[str] = mapped_column(String(32), nullable=False, default="annual")
    period_label: Mapped[str | None] = mapped_column(String(64), nullable=True)
    period_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    period_end: Mapped[date | None] = mapped_column(Date, nullable=True)
    publication_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="XOF")
    accounting_standard: Mapped[str | None] = mapped_column(String(32), nullable=True)
    source_id: Mapped[str] = mapped_column(String(36), ForeignKey("source_registry.id", ondelete="RESTRICT"), nullable=False)
    source_document_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("source_documents.id", ondelete="SET NULL"), nullable=True
    )
    extraction_method: Mapped[str | None] = mapped_column(String(64), nullable=True)
    coverage_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    quality_flag: Mapped[str] = mapped_column(String(32), nullable=False, default="reported")
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class Dividend(TimestampMixin, Base):
    __tablename__ = "dividends"
    __table_args__ = (
        UniqueConstraint(
            "company_symbol",
            "fiscal_year",
            "dividend_type",
            "ex_date",
            "source_document_id",
            name="uq_dividend_symbol_year_type_ex_doc",
        ),
        Index("ix_dividends_symbol_payment", "company_symbol", "payment_date"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_symbol: Mapped[str] = mapped_column(String(24), nullable=False)
    fiscal_year: Mapped[int] = mapped_column(Integer, nullable=False)
    dividend_type: Mapped[str] = mapped_column(String(32), nullable=False, default="final")
    dividend_per_share: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    gross_amount_total: Mapped[Decimal | None] = mapped_column(Numeric(22, 2), nullable=True)
    payout_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="XOF")
    declaration_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    ex_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    record_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    payment_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_id: Mapped[str] = mapped_column(String(36), ForeignKey("source_registry.id", ondelete="RESTRICT"), nullable=False)
    source_document_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("source_documents.id", ondelete="SET NULL"), nullable=True
    )
    quality_flag: Mapped[str] = mapped_column(String(32), nullable=False, default="reported")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class CorporateAction(TimestampMixin, Base):
    __tablename__ = "corporate_actions"
    __table_args__ = (
        UniqueConstraint(
            "company_symbol",
            "action_type",
            "effective_date",
            "source_document_id",
            name="uq_corp_action_symbol_type_date_doc",
        ),
        Index("ix_corporate_actions_symbol_effective", "company_symbol", "effective_date"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_symbol: Mapped[str] = mapped_column(String(24), nullable=False)
    action_type: Mapped[str] = mapped_column(String(64), nullable=False)
    announced_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    reference_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    ratio_numerator: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ratio_denominator: Mapped[int | None] = mapped_column(Integer, nullable=True)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 6), nullable=True)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="XOF")
    source_id: Mapped[str] = mapped_column(String(36), ForeignKey("source_registry.id", ondelete="RESTRICT"), nullable=False)
    source_document_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("source_documents.id", ondelete="SET NULL"), nullable=True
    )
    quality_flag: Mapped[str] = mapped_column(String(32), nullable=False, default="reported")
    details_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class DailyFactor(Base):
    __tablename__ = "daily_factors"
    __table_args__ = (UniqueConstraint("company_symbol", "factor_date", name="uq_daily_factors_company_date"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_symbol: Mapped[str] = mapped_column(String(24), nullable=False)
    factor_date: Mapped[date] = mapped_column(Date, nullable=False)
    financial_quality_score: Mapped[float] = mapped_column(Float, nullable=False)
    valuation_score: Mapped[float] = mapped_column(Float, nullable=False)
    dividend_score: Mapped[float] = mapped_column(Float, nullable=False)
    growth_capital_score: Mapped[float] = mapped_column(Float, nullable=False)
    liquidity_marketability_score: Mapped[float] = mapped_column(Float, nullable=False)
    technical_regime_score: Mapped[float] = mapped_column(Float, nullable=False)
    sentiment_context_score: Mapped[float] = mapped_column(Float, nullable=False)
    coverage_ratio: Mapped[float] = mapped_column(Float, nullable=False)
    total_score: Mapped[float] = mapped_column(Float, nullable=False)
    recommendation: Mapped[str] = mapped_column(String(32), nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    flags_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class CompanySnapshot(TimestampMixin, Base):
    __tablename__ = "company_snapshots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_symbol: Mapped[str] = mapped_column(String(24), unique=True, nullable=False)
    snapshot_date: Mapped[date] = mapped_column(Date, nullable=False)
    total_score: Mapped[float] = mapped_column(Float, nullable=False)
    recommendation: Mapped[str] = mapped_column(String(32), nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    data_coverage: Mapped[float] = mapped_column(Float, nullable=False)
    measured_fields: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    estimated_fields: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    missing_fields: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    summary_flags: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class RiskFlag(Base):
    __tablename__ = "risk_flags"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_symbol: Mapped[str] = mapped_column(String(24), nullable=False)
    snapshot_date: Mapped[date] = mapped_column(Date, nullable=False)
    flag_code: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    cap_recommendation: Mapped[str | None] = mapped_column(String(32), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class ValuationBand(Base):
    __tablename__ = "valuation_bands"
    __table_args__ = (UniqueConstraint("company_symbol", "snapshot_date", "method", name="uq_valuation_company_date_method"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_symbol: Mapped[str] = mapped_column(String(24), nullable=False)
    snapshot_date: Mapped[date] = mapped_column(Date, nullable=False)
    method: Mapped[str] = mapped_column(String(64), nullable=False)
    lower_bound: Mapped[Decimal | None] = mapped_column(Numeric(22, 2), nullable=True)
    fair_value: Mapped[Decimal | None] = mapped_column(Numeric(22, 2), nullable=True)
    upper_bound: Mapped[Decimal | None] = mapped_column(Numeric(22, 2), nullable=True)
    margin_of_safety: Mapped[float | None] = mapped_column(Float, nullable=True)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="XOF")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class UserProfile(TimestampMixin, Base):
    __tablename__ = "user_profiles"
    __table_args__ = (
        UniqueConstraint("supabase_user_id", name="uq_user_profiles_supabase_user_id"),
        UniqueConstraint("email", name="uq_user_profiles_email"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    supabase_user_id: Mapped[str] = mapped_column(String(128), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class UserRole(TimestampMixin, Base):
    __tablename__ = "user_roles"
    __table_args__ = (
        UniqueConstraint("user_profile_id", "role", name="uq_user_roles_profile_role"),
        Index("ix_user_roles_role", "role"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    assigned_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)


class PlanSubscription(TimestampMixin, Base):
    __tablename__ = "plan_subscriptions"
    __table_args__ = (Index("ix_plan_subscriptions_profile_status", "user_profile_id", "status"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False
    )
    plan_code: Mapped[str] = mapped_column(String(32), nullable=False, default="standard")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    provider: Mapped[str | None] = mapped_column(String(64), nullable=True)
    external_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)
    quota_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class BillingCheckoutSession(TimestampMixin, Base):
    __tablename__ = "billing_checkout_sessions"
    __table_args__ = (
        UniqueConstraint("external_reference", name="uq_billing_checkout_sessions_reference"),
        UniqueConstraint(
            "provider",
            "provider_transaction_id",
            name="uq_billing_checkout_sessions_provider_transaction",
        ),
        Index("ix_billing_checkout_sessions_profile_created", "user_profile_id", "created_at"),
        Index("ix_billing_checkout_sessions_status", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False
    )
    target_plan_code: Mapped[str] = mapped_column(String(32), nullable=False)
    provider: Mapped[str] = mapped_column(String(64), nullable=False, default="feexpay")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="created")
    amount_minor: Mapped[int] = mapped_column(Integer, nullable=False)
    currency_iso: Mapped[str] = mapped_column(String(8), nullable=False, default="XOF")
    external_reference: Mapped[str] = mapped_column(String(128), nullable=False)
    provider_transaction_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    provider_transaction_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)
    provider_status: Mapped[str | None] = mapped_column(String(64), nullable=True)
    provider_payment_token: Mapped[str | None] = mapped_column(String(255), nullable=True)
    provider_payment_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    callback_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    canceled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class BillingWebhookEvent(Base):
    __tablename__ = "billing_webhook_events"
    __table_args__ = (
        UniqueConstraint("provider", "payload_sha256", name="uq_billing_webhook_events_provider_payload_sha"),
        Index("ix_billing_webhook_events_provider_event", "provider", "provider_event_id"),
        Index("ix_billing_webhook_events_received", "received_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    provider: Mapped[str] = mapped_column(String(64), nullable=False, default="feexpay")
    provider_event_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    event_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    checkout_session_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("billing_checkout_sessions.id", ondelete="SET NULL"), nullable=True
    )
    payload_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    signature_header: Mapped[str | None] = mapped_column(Text, nullable=True)
    headers_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    payload_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    processing_status: Mapped[str] = mapped_column(String(32), nullable=False, default="received")
    error_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AppSession(TimestampMixin, Base):
    __tablename__ = "app_sessions"
    __table_args__ = (
        UniqueConstraint("session_token_hash", name="uq_app_sessions_token_hash"),
        Index("ix_app_sessions_profile_expires", "user_profile_id", "expires_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False
    )
    session_token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class UserPreference(TimestampMixin, Base):
    __tablename__ = "user_preferences"
    __table_args__ = (UniqueConstraint("user_profile_id", name="uq_user_preferences_profile"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False
    )
    risk_profile: Mapped[str] = mapped_column(String(32), nullable=False, default="equilibre")
    whatsapp_number: Mapped[str | None] = mapped_column(String(32), nullable=True)
    whatsapp_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    auto_send: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    audio_duration: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    video_duration: Mapped[int] = mapped_column(Integer, nullable=False, default=90)
    level: Mapped[str] = mapped_column(String(32), nullable=False, default="intermediaire")
    style: Mapped[str] = mapped_column(String(32), nullable=False, default="concis")


class InvestorProfileAssessment(TimestampMixin, Base):
    __tablename__ = "investor_profile_assessments"
    __table_args__ = (
        UniqueConstraint("user_profile_id", name="uq_investor_profile_assessments_profile"),
        Index("ix_investor_profile_assessments_profile_updated", "user_profile_id", "updated_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False
    )
    assessment_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class WhatsAppAccount(TimestampMixin, Base):
    __tablename__ = "whatsapp_accounts"
    __table_args__ = (
        UniqueConstraint("user_profile_id", name="uq_whatsapp_accounts_profile"),
        UniqueConstraint("phone_e164", name="uq_whatsapp_accounts_phone"),
        Index("ix_whatsapp_accounts_status", "verification_status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False
    )
    phone_e164: Mapped[str | None] = mapped_column(String(32), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unlinked")
    provider_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verification_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    opt_in_captured_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    opt_out_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_inbound_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_outbound_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class WhatsAppVerificationChallenge(TimestampMixin, Base):
    __tablename__ = "whatsapp_verification_challenges"
    __table_args__ = (
        Index("ix_whatsapp_verification_challenges_profile_created", "user_profile_id", "created_at"),
        Index("ix_whatsapp_verification_challenges_phone_created", "phone_e164", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False
    )
    whatsapp_account_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("whatsapp_accounts.id", ondelete="SET NULL"), nullable=True
    )
    phone_e164: Mapped[str] = mapped_column(String(32), nullable=False)
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    attempts_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    provider_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    provider_message_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class WhatsAppMessage(TimestampMixin, Base):
    __tablename__ = "whatsapp_messages"
    __table_args__ = (
        UniqueConstraint("provider_name", "provider_message_id", name="uq_whatsapp_messages_provider_message"),
        Index("ix_whatsapp_messages_profile_created", "user_profile_id", "created_at"),
        Index("ix_whatsapp_messages_account_created", "whatsapp_account_id", "created_at"),
        Index("ix_whatsapp_messages_analysis_created", "analysis_run_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False
    )
    whatsapp_account_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("whatsapp_accounts.id", ondelete="SET NULL"), nullable=True
    )
    analysis_run_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("analysis_runs.id", ondelete="SET NULL"), nullable=True
    )
    company_symbol: Mapped[str | None] = mapped_column(String(24), nullable=True)
    company_name_snapshot: Mapped[str | None] = mapped_column(String(255), nullable=True)
    direction: Mapped[str] = mapped_column(String(16), nullable=False, default="outbound")
    message_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    trigger_source: Mapped[str | None] = mapped_column(String(16), nullable=True)
    recipient_phone_e164: Mapped[str | None] = mapped_column(String(32), nullable=True)
    asset_types_json: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    body_text: Mapped[str] = mapped_column(Text, nullable=False)
    provider_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    provider_message_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    provider_status: Mapped[str] = mapped_column(String(32), nullable=False, default="queued")
    error_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AuthAuditEvent(Base):
    __tablename__ = "auth_audit_events"
    __table_args__ = (Index("ix_auth_audit_events_profile_created", "user_profile_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_profile_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("user_profiles.id", ondelete="SET NULL"), nullable=True
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    event_status: Mapped[str] = mapped_column(String(32), nullable=False, default="success")
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class AnalysisRun(Base):
    __tablename__ = "analysis_runs"
    __table_args__ = (
        Index("ix_analysis_runs_symbol_started", "company_symbol", "started_at"),
        Index("ix_analysis_runs_profile_started", "requested_by_profile_id", "started_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    requested_by_profile_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("user_profiles.id", ondelete="SET NULL"), nullable=True
    )
    company_symbol: Mapped[str] = mapped_column(String(24), nullable=False)
    mode: Mapped[str] = mapped_column(String(32), nullable=False)
    profile: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="running")
    prompt_version: Mapped[str] = mapped_column(String(64), nullable=False)
    deterministic_score: Mapped[float] = mapped_column(Float, nullable=False)
    deterministic_recommendation: Mapped[str] = mapped_column(String(32), nullable=False)
    deterministic_confidence: Mapped[float] = mapped_column(Float, nullable=False)
    data_coverage: Mapped[float] = mapped_column(Float, nullable=False)
    caps_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    red_flags_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    model_used: Mapped[str | None] = mapped_column(String(128), nullable=True)
    provider_used: Mapped[str | None] = mapped_column(String(64), nullable=True)
    llm_latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    llm_input_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    llm_output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    llm_estimated_cost_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    llm_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    fallback_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    second_opinion_used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    second_opinion_model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    second_opinion_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AnalysisReport(Base):
    __tablename__ = "analysis_reports"
    __table_args__ = (UniqueConstraint("analysis_run_id", name="uq_analysis_reports_run"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    analysis_run_id: Mapped[str] = mapped_column(String(36), ForeignKey("analysis_runs.id", ondelete="CASCADE"), nullable=False)
    company_symbol: Mapped[str] = mapped_column(String(24), nullable=False)
    report_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    markdown_report: Mapped[str] = mapped_column(Text, nullable=False)
    recommendation: Mapped[str] = mapped_column(String(32), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    model_used: Mapped[str | None] = mapped_column(String(128), nullable=True)
    provider_used: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class AnalysisCitation(Base):
    __tablename__ = "analysis_citations"
    __table_args__ = (
        Index("ix_analysis_citations_run_rank", "analysis_run_id", "citation_rank"),
        UniqueConstraint("analysis_run_id", "citation_rank", name="uq_analysis_citations_run_rank"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    analysis_run_id: Mapped[str] = mapped_column(String(36), ForeignKey("analysis_runs.id", ondelete="CASCADE"), nullable=False)
    citation_rank: Mapped[int] = mapped_column(Integer, nullable=False)
    citation_id: Mapped[str] = mapped_column(String(64), nullable=False)
    source_document_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("source_documents.id", ondelete="SET NULL"), nullable=True
    )
    chunk_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("document_chunks.id", ondelete="SET NULL"), nullable=True)
    source_domain: Mapped[str] = mapped_column(String(255), nullable=False)
    doc_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    doc_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    excerpt: Mapped[str] = mapped_column(Text, nullable=False)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    evidence_type: Mapped[str] = mapped_column(String(32), nullable=False, default="internal_rag")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class DocumentChunk(TimestampMixin, Base):
    __tablename__ = "document_chunks"
    __table_args__ = (
        UniqueConstraint("source_document_id", "chunk_index", "page_number", name="uq_doc_chunk_doc_chunk_page"),
        Index("ix_document_chunks_symbol_year", "company_symbol", "doc_year"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    source_document_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("source_documents.id", ondelete="SET NULL"), nullable=True
    )
    company_symbol: Mapped[str | None] = mapped_column(String(24), nullable=True)
    source_domain: Mapped[str] = mapped_column(String(255), nullable=False)
    doc_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    doc_type: Mapped[str] = mapped_column(String(64), nullable=False)
    language: Mapped[str] = mapped_column(String(12), nullable=False, default="fr")
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, nullable=False)
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    chunk_checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    document_checksum: Mapped[str | None] = mapped_column(String(64), nullable=True)
    document_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    is_evidence_strong: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class DocumentEmbedding(Base):
    __tablename__ = "document_embeddings"
    __table_args__ = (
        UniqueConstraint("chunk_id", "embedding_model", name="uq_doc_embedding_chunk_model"),
        Index("ix_document_embeddings_model", "embedding_model"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    chunk_id: Mapped[str] = mapped_column(String(36), ForeignKey("document_chunks.id", ondelete="CASCADE"), nullable=False)
    embedding_model: Mapped[str] = mapped_column(String(128), nullable=False, default="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
    embedding_dim: Mapped[int] = mapped_column(Integer, nullable=False, default=EMBEDDING_DIM)
    embedding_vector: Mapped[list[float] | dict] = mapped_column(_embedding_column_type(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class CitationRecord(Base):
    __tablename__ = "citation_records"
    __table_args__ = (Index("ix_citation_records_symbol_created", "company_symbol", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    company_symbol: Mapped[str | None] = mapped_column(String(24), nullable=True)
    chunk_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("document_chunks.id", ondelete="SET NULL"), nullable=True)
    source_document_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("source_documents.id", ondelete="SET NULL"), nullable=True
    )
    score: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class NewsArticle(TimestampMixin, Base):
    __tablename__ = "news_articles"
    __table_args__ = (
        UniqueConstraint("source_url", "content_checksum", name="uq_news_url_checksum"),
        Index("ix_news_articles_symbol_published", "company_symbol", "published_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_symbol: Mapped[str | None] = mapped_column(String(24), nullable=True)
    source_domain: Mapped[str] = mapped_column(String(255), nullable=False)
    source_classification: Mapped[str] = mapped_column(String(32), nullable=False, default="news")
    source_confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    body_text: Mapped[str] = mapped_column(Text, nullable=False)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(12), nullable=False, default="fr")
    content_checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    relevance_label: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    relevance_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    sentiment_label: Mapped[str] = mapped_column(String(16), nullable=False, default="neutral")
    sentiment_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    is_deduplicated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_relevant: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    batch_id: Mapped[str | None] = mapped_column(String(64), nullable=True)


class SentimentSnapshot(Base):
    __tablename__ = "sentiment_snapshots"
    __table_args__ = (
        UniqueConstraint("snapshot_date", "company_symbol", name="uq_sentiment_snapshot_date_symbol"),
        Index("ix_sentiment_snapshots_date", "snapshot_date"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    snapshot_date: Mapped[date] = mapped_column(Date, nullable=False)
    company_symbol: Mapped[str | None] = mapped_column(String(24), nullable=True)
    article_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    relevant_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    positive_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    negative_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    neutral_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sentiment_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    narrative_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_mix_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class PriceIntraday(Base):
    __tablename__ = "price_intraday"
    __table_args__ = (
        UniqueConstraint("company_symbol", "snapshot_time", "source_id", name="uq_intraday_symbol_time_source"),
        Index("ix_price_intraday_symbol_time", "company_symbol", "snapshot_time"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_symbol: Mapped[str] = mapped_column(String(24), nullable=False)
    snapshot_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_price: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    day_change_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    cumulative_volume: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    source_id: Mapped[str] = mapped_column(String(36), ForeignKey("source_registry.id", ondelete="RESTRICT"), nullable=False)
    source_payload_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("raw_http_payloads.id", ondelete="SET NULL"), nullable=True
    )
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class RealtimeEvent(Base):
    __tablename__ = "realtime_events"
    __table_args__ = (Index("ix_realtime_events_symbol_time", "company_symbol", "event_time"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    company_symbol: Mapped[str] = mapped_column(String(24), nullable=False)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    message: Mapped[str] = mapped_column(String(500), nullable=False)
    context_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    llm_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    llm_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class AlertDispatch(Base):
    __tablename__ = "alert_dispatches"
    __table_args__ = (Index("ix_alert_dispatches_event_channel", "event_id", "channel"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    event_id: Mapped[str] = mapped_column(String(36), ForeignKey("realtime_events.id", ondelete="CASCADE"), nullable=False)
    channel: Mapped[str] = mapped_column(String(32), nullable=False)
    dispatch_status: Mapped[str] = mapped_column(String(32), nullable=False, default="queued")
    dispatched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class TrainingTrack(TimestampMixin, Base):
    __tablename__ = "training_tracks"
    __table_args__ = (
        UniqueConstraint("slug", name="uq_training_tracks_slug"),
        Index("ix_training_tracks_order", "order_index"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    slug: Mapped[str] = mapped_column(String(160), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    level: Mapped[str] = mapped_column(String(64), nullable=False)
    callout: Mapped[str | None] = mapped_column(Text, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class TrainingCourse(TimestampMixin, Base):
    __tablename__ = "training_courses"
    __table_args__ = (
        UniqueConstraint("slug", name="uq_training_courses_slug"),
        Index("ix_training_courses_track_order", "track_id", "order_index"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    track_id: Mapped[str] = mapped_column(String(36), ForeignKey("training_tracks.id", ondelete="CASCADE"), nullable=False)
    slug: Mapped[str] = mapped_column(String(160), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    overview: Mapped[str] = mapped_column(Text, nullable=False)
    cover_image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    estimated_duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class TrainingLesson(TimestampMixin, Base):
    __tablename__ = "training_lessons"
    __table_args__ = (
        UniqueConstraint("course_id", "slug", name="uq_training_lessons_course_slug"),
        Index("ix_training_lessons_course_order", "course_id", "order_index"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    course_id: Mapped[str] = mapped_column(String(36), ForeignKey("training_courses.id", ondelete="CASCADE"), nullable=False)
    slug: Mapped[str] = mapped_column(String(160), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    content_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    estimated_duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class TrainingResource(TimestampMixin, Base):
    __tablename__ = "training_resources"
    __table_args__ = (Index("ix_training_resources_lesson_order", "lesson_id", "order_index"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    lesson_id: Mapped[str] = mapped_column(String(36), ForeignKey("training_lessons.id", ondelete="CASCADE"), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    mime_type: Mapped[str | None] = mapped_column(String(255), nullable=True)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_downloadable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class UserTrainingCourseProgress(TimestampMixin, Base):
    __tablename__ = "user_training_course_progress"
    __table_args__ = (
        UniqueConstraint("user_profile_id", "course_id", name="uq_training_course_progress_profile_course"),
        UniqueConstraint("user_key", "course_id", name="uq_training_course_progress_user_course"),
        Index("ix_training_course_progress_profile_updated", "user_profile_id", "updated_at"),
        Index("ix_training_course_progress_user_updated", "user_key", "updated_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_key: Mapped[str] = mapped_column(String(160), nullable=False)
    user_profile_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=True
    )
    course_id: Mapped[str] = mapped_column(String(36), ForeignKey("training_courses.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="not_started")
    completion_percent: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    last_lesson_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("training_lessons.id", ondelete="SET NULL"), nullable=True
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class UserTrainingLessonProgress(TimestampMixin, Base):
    __tablename__ = "user_training_lesson_progress"
    __table_args__ = (
        UniqueConstraint("user_profile_id", "lesson_id", name="uq_training_lesson_progress_profile_lesson"),
        UniqueConstraint("user_key", "lesson_id", name="uq_training_lesson_progress_user_lesson"),
        Index("ix_training_lesson_progress_profile_updated", "user_profile_id", "updated_at"),
        Index("ix_training_lesson_progress_user_updated", "user_key", "updated_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_key: Mapped[str] = mapped_column(String(160), nullable=False)
    user_profile_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=True
    )
    lesson_id: Mapped[str] = mapped_column(String(36), ForeignKey("training_lessons.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="not_started")
    completion_percent: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    last_position_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
