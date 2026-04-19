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
    source_domain: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    first_listed_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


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
    embedding_model: Mapped[str] = mapped_column(String(128), nullable=False, default="BAAI/bge-m3")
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
