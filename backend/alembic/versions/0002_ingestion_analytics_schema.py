"""Add ingestion and analytics schema."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0002_ingestion_analytics_schema"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("source_registry", sa.Column("parser_name", sa.String(length=128), nullable=False, server_default="generic_parser"))
    op.add_column("source_registry", sa.Column("priority", sa.Integer(), nullable=False, server_default="100"))
    op.add_column("source_registry", sa.Column("min_delay_seconds", sa.Float(), nullable=False, server_default="0.5"))
    op.add_column("source_registry", sa.Column("max_retries", sa.Integer(), nullable=False, server_default="2"))
    op.add_column("source_registry", sa.Column("backoff_factor", sa.Float(), nullable=False, server_default="1.5"))
    op.add_column("source_registry", sa.Column("classification", sa.String(length=32), nullable=False, server_default="official"))
    op.add_column("source_registry", sa.Column("trust_score", sa.Float(), nullable=False, server_default="0.5"))
    op.add_column("source_registry", sa.Column("source_metadata", sa.JSON(), nullable=True))

    op.create_table(
        "listed_companies",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("symbol", sa.String(length=24), nullable=False),
        sa.Column("company_name", sa.String(length=255), nullable=False),
        sa.Column("isin", sa.String(length=32), nullable=True),
        sa.Column("sector", sa.String(length=128), nullable=True),
        sa.Column("source_domain", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("first_listed_date", sa.Date(), nullable=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id", name="pk_listed_companies"),
        sa.UniqueConstraint("symbol", name="uq_listed_companies_symbol"),
    )

    op.create_table(
        "ingestion_runs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("source_id", sa.String(length=36), nullable=False),
        sa.Column("run_type", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("requested_from_date", sa.Date(), nullable=True),
        sa.Column("requested_to_date", sa.Date(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("records_seen", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("records_written", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("errors_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["source_id"], ["source_registry.id"], name="fk_ingestion_runs_source_id_source_registry"),
        sa.PrimaryKeyConstraint("id", name="pk_ingestion_runs"),
    )

    op.create_table(
        "raw_http_payloads",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("ingestion_run_id", sa.String(length=36), nullable=True),
        sa.Column("source_id", sa.String(length=36), nullable=False),
        sa.Column("request_method", sa.String(length=8), nullable=False, server_default="GET"),
        sa.Column("request_url", sa.Text(), nullable=False),
        sa.Column("response_status", sa.Integer(), nullable=True),
        sa.Column("response_headers", sa.JSON(), nullable=True),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("content_type", sa.String(length=255), nullable=True),
        sa.Column("content_length", sa.BigInteger(), nullable=True),
        sa.Column("payload_sha256", sa.String(length=64), nullable=False),
        sa.Column("payload_path", sa.Text(), nullable=False),
        sa.Column("is_duplicate", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("parser_name", sa.String(length=128), nullable=False),
        sa.Column("source_classification", sa.String(length=32), nullable=False),
        sa.Column("source_confidence", sa.Float(), nullable=False),
        sa.Column("ssl_verification_enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["ingestion_run_id"], ["ingestion_runs.id"], name="fk_raw_http_payloads_ingestion_run_id_ingestion_runs"),
        sa.ForeignKeyConstraint(["source_id"], ["source_registry.id"], name="fk_raw_http_payloads_source_id_source_registry"),
        sa.PrimaryKeyConstraint("id", name="pk_raw_http_payloads"),
        sa.UniqueConstraint("request_url", "payload_sha256", name="uq_raw_http_payload_url_sha"),
    )
    op.create_index("ix_raw_http_payloads_request_url", "raw_http_payloads", ["request_url"])

    op.create_table(
        "source_documents",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("source_id", sa.String(length=36), nullable=False),
        sa.Column("ingestion_run_id", sa.String(length=36), nullable=True),
        sa.Column("company_symbol", sa.String(length=24), nullable=True),
        sa.Column("document_type", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("document_date", sa.Date(), nullable=True),
        sa.Column("document_url", sa.Text(), nullable=False),
        sa.Column("discovered_from_url", sa.Text(), nullable=True),
        sa.Column("file_sha256", sa.String(length=64), nullable=True),
        sa.Column("file_path", sa.Text(), nullable=True),
        sa.Column("mime_type", sa.String(length=128), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="discovered"),
        sa.Column("classification", sa.String(length=32), nullable=False, server_default="official"),
        sa.Column("source_confidence", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column("gap_reason", sa.Text(), nullable=True),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["ingestion_run_id"], ["ingestion_runs.id"], name="fk_source_documents_ingestion_run_id_ingestion_runs"),
        sa.ForeignKeyConstraint(["source_id"], ["source_registry.id"], name="fk_source_documents_source_id_source_registry"),
        sa.PrimaryKeyConstraint("id", name="pk_source_documents"),
    )

    op.create_table(
        "ingestion_gaps",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("source_id", sa.String(length=36), nullable=False),
        sa.Column("company_symbol", sa.String(length=24), nullable=True),
        sa.Column("gap_type", sa.String(length=64), nullable=False),
        sa.Column("gap_year", sa.Integer(), nullable=True),
        sa.Column("reference_url", sa.Text(), nullable=True),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="open"),
        sa.Column("discovered_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["source_id"], ["source_registry.id"], name="fk_ingestion_gaps_source_id_source_registry"),
        sa.PrimaryKeyConstraint("id", name="pk_ingestion_gaps"),
    )

    op.create_table(
        "market_prices_daily",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("company_symbol", sa.String(length=24), nullable=False),
        sa.Column("trade_date", sa.Date(), nullable=False),
        sa.Column("open_price", sa.Numeric(precision=18, scale=6), nullable=False),
        sa.Column("high_price", sa.Numeric(precision=18, scale=6), nullable=False),
        sa.Column("low_price", sa.Numeric(precision=18, scale=6), nullable=False),
        sa.Column("close_price", sa.Numeric(precision=18, scale=6), nullable=False),
        sa.Column("volume", sa.BigInteger(), nullable=True),
        sa.Column("value_traded", sa.Numeric(precision=20, scale=2), nullable=True),
        sa.Column("currency", sa.String(length=8), nullable=False, server_default="XOF"),
        sa.Column("source_id", sa.String(length=36), nullable=False),
        sa.Column("source_payload_id", sa.String(length=36), nullable=True),
        sa.Column("quality_flag", sa.String(length=32), nullable=False, server_default="raw"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["source_id"], ["source_registry.id"], name="fk_market_prices_daily_source_id_source_registry"),
        sa.ForeignKeyConstraint(["source_payload_id"], ["raw_http_payloads.id"], name="fk_market_prices_daily_source_payload_id_raw_http_payloads"),
        sa.PrimaryKeyConstraint("id", name="pk_market_prices_daily"),
        sa.UniqueConstraint("company_symbol", "trade_date", "source_id", name="uq_price_symbol_date_source"),
    )
    op.create_index("ix_market_prices_daily_symbol_date", "market_prices_daily", ["company_symbol", "trade_date"])

    op.create_table(
        "financial_statement_lines",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("company_symbol", sa.String(length=24), nullable=False),
        sa.Column("fiscal_year", sa.Integer(), nullable=False),
        sa.Column("statement_type", sa.String(length=32), nullable=False),
        sa.Column("line_code", sa.String(length=64), nullable=False),
        sa.Column("line_label", sa.String(length=255), nullable=False),
        sa.Column("amount", sa.Numeric(precision=22, scale=2), nullable=False),
        sa.Column("currency", sa.String(length=8), nullable=False, server_default="XOF"),
        sa.Column("source_id", sa.String(length=36), nullable=False),
        sa.Column("source_document_id", sa.String(length=36), nullable=True),
        sa.Column("quality_flag", sa.String(length=32), nullable=False, server_default="reported"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["source_id"], ["source_registry.id"], name="fk_financial_statement_lines_source_id_source_registry"),
        sa.ForeignKeyConstraint(["source_document_id"], ["source_documents.id"], name="fk_fin_stmt_lines_source_doc_id_src_docs"),
        sa.PrimaryKeyConstraint("id", name="pk_financial_statement_lines"),
        sa.UniqueConstraint(
            "company_symbol",
            "fiscal_year",
            "statement_type",
            "line_code",
            "source_document_id",
            name="uq_fin_line_company_year_statement_code_doc",
        ),
    )

    op.create_table(
        "daily_factors",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("company_symbol", sa.String(length=24), nullable=False),
        sa.Column("factor_date", sa.Date(), nullable=False),
        sa.Column("financial_quality_score", sa.Float(), nullable=False),
        sa.Column("valuation_score", sa.Float(), nullable=False),
        sa.Column("dividend_score", sa.Float(), nullable=False),
        sa.Column("growth_capital_score", sa.Float(), nullable=False),
        sa.Column("liquidity_marketability_score", sa.Float(), nullable=False),
        sa.Column("technical_regime_score", sa.Float(), nullable=False),
        sa.Column("sentiment_context_score", sa.Float(), nullable=False),
        sa.Column("coverage_ratio", sa.Float(), nullable=False),
        sa.Column("total_score", sa.Float(), nullable=False),
        sa.Column("recommendation", sa.String(length=32), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=False),
        sa.Column("flags_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id", name="pk_daily_factors"),
        sa.UniqueConstraint("company_symbol", "factor_date", name="uq_daily_factors_company_date"),
    )

    op.create_table(
        "company_snapshots",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("company_symbol", sa.String(length=24), nullable=False),
        sa.Column("snapshot_date", sa.Date(), nullable=False),
        sa.Column("total_score", sa.Float(), nullable=False),
        sa.Column("recommendation", sa.String(length=32), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=False),
        sa.Column("data_coverage", sa.Float(), nullable=False),
        sa.Column("measured_fields", sa.JSON(), nullable=True),
        sa.Column("estimated_fields", sa.JSON(), nullable=True),
        sa.Column("missing_fields", sa.JSON(), nullable=True),
        sa.Column("summary_flags", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id", name="pk_company_snapshots"),
        sa.UniqueConstraint("company_symbol", name="uq_company_snapshots_company_symbol"),
    )

    op.create_table(
        "risk_flags",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("company_symbol", sa.String(length=24), nullable=False),
        sa.Column("snapshot_date", sa.Date(), nullable=False),
        sa.Column("flag_code", sa.String(length=64), nullable=False),
        sa.Column("severity", sa.String(length=32), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("cap_recommendation", sa.String(length=32), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id", name="pk_risk_flags"),
    )

    op.create_table(
        "valuation_bands",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("company_symbol", sa.String(length=24), nullable=False),
        sa.Column("snapshot_date", sa.Date(), nullable=False),
        sa.Column("method", sa.String(length=64), nullable=False),
        sa.Column("lower_bound", sa.Numeric(precision=22, scale=2), nullable=True),
        sa.Column("fair_value", sa.Numeric(precision=22, scale=2), nullable=True),
        sa.Column("upper_bound", sa.Numeric(precision=22, scale=2), nullable=True),
        sa.Column("margin_of_safety", sa.Float(), nullable=True),
        sa.Column("currency", sa.String(length=8), nullable=False, server_default="XOF"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id", name="pk_valuation_bands"),
        sa.UniqueConstraint("company_symbol", "snapshot_date", "method", name="uq_valuation_company_date_method"),
    )


def downgrade() -> None:
    op.drop_table("valuation_bands")
    op.drop_table("risk_flags")
    op.drop_table("company_snapshots")
    op.drop_table("daily_factors")
    op.drop_table("financial_statement_lines")

    op.drop_index("ix_market_prices_daily_symbol_date", table_name="market_prices_daily")
    op.drop_table("market_prices_daily")

    op.drop_table("ingestion_gaps")
    op.drop_table("source_documents")

    op.drop_index("ix_raw_http_payloads_request_url", table_name="raw_http_payloads")
    op.drop_table("raw_http_payloads")

    op.drop_table("ingestion_runs")
    op.drop_table("listed_companies")

    op.drop_column("source_registry", "source_metadata")
    op.drop_column("source_registry", "trust_score")
    op.drop_column("source_registry", "classification")
    op.drop_column("source_registry", "backoff_factor")
    op.drop_column("source_registry", "max_retries")
    op.drop_column("source_registry", "min_delay_seconds")
    op.drop_column("source_registry", "priority")
    op.drop_column("source_registry", "parser_name")
