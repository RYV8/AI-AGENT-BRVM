"""Add foundational data entities for aliases, periods, dividends and indices."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0006_foundational_data_schema"
down_revision = "0005_analysis_orchestrator"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("listed_companies", sa.Column("country", sa.String(length=128), nullable=True))
    op.add_column("listed_companies", sa.Column("website_url", sa.Text(), nullable=True))
    op.add_column("listed_companies", sa.Column("investor_relations_url", sa.Text(), nullable=True))

    op.create_table(
        "company_aliases",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("company_symbol", sa.String(length=24), nullable=False),
        sa.Column("alias_type", sa.String(length=32), nullable=False, server_default="name"),
        sa.Column("alias_value", sa.String(length=255), nullable=False),
        sa.Column("normalized_value", sa.String(length=255), nullable=False),
        sa.Column("source_domain", sa.String(length=255), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["company_symbol"], ["listed_companies.symbol"], name="fk_company_aliases_company_symbol_listed_companies", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_company_aliases"),
        sa.UniqueConstraint("company_symbol", "alias_value", name="uq_company_alias_symbol_value"),
    )
    op.create_index("ix_company_aliases_normalized_value", "company_aliases", ["normalized_value"])

    op.create_table(
        "market_indices",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("index_code", sa.String(length=64), nullable=False),
        sa.Column("index_name", sa.String(length=255), nullable=False),
        sa.Column("snapshot_date", sa.Date(), nullable=False),
        sa.Column("index_value", sa.Numeric(precision=18, scale=6), nullable=False),
        sa.Column("day_change_pct", sa.Float(), nullable=True),
        sa.Column("volume", sa.BigInteger(), nullable=True),
        sa.Column("currency", sa.String(length=8), nullable=False, server_default="XOF"),
        sa.Column("source_id", sa.String(length=36), nullable=False),
        sa.Column("source_payload_id", sa.String(length=36), nullable=True),
        sa.Column("quality_flag", sa.String(length=32), nullable=False, server_default="reported"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["source_id"], ["source_registry.id"], name="fk_market_indices_source_id_source_registry", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["source_payload_id"], ["raw_http_payloads.id"], name="fk_market_indices_source_payload_id_raw_http_payloads", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_market_indices"),
        sa.UniqueConstraint("index_code", "snapshot_date", "source_id", name="uq_market_index_code_date_source"),
    )
    op.create_index("ix_market_indices_code_date", "market_indices", ["index_code", "snapshot_date"])

    op.create_table(
        "financial_periods",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("company_symbol", sa.String(length=24), nullable=False),
        sa.Column("fiscal_year", sa.Integer(), nullable=False),
        sa.Column("period_type", sa.String(length=32), nullable=False, server_default="annual"),
        sa.Column("period_label", sa.String(length=64), nullable=True),
        sa.Column("period_start", sa.Date(), nullable=True),
        sa.Column("period_end", sa.Date(), nullable=True),
        sa.Column("publication_date", sa.Date(), nullable=True),
        sa.Column("currency", sa.String(length=8), nullable=False, server_default="XOF"),
        sa.Column("accounting_standard", sa.String(length=32), nullable=True),
        sa.Column("source_id", sa.String(length=36), nullable=False),
        sa.Column("source_document_id", sa.String(length=36), nullable=True),
        sa.Column("extraction_method", sa.String(length=64), nullable=True),
        sa.Column("coverage_ratio", sa.Float(), nullable=True),
        sa.Column("quality_flag", sa.String(length=32), nullable=False, server_default="reported"),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["source_id"], ["source_registry.id"], name="fk_financial_periods_source_id_source_registry", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["source_document_id"], ["source_documents.id"], name="fk_financial_periods_source_document_id_source_documents", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_financial_periods"),
        sa.UniqueConstraint("company_symbol", "fiscal_year", "period_type", "source_document_id", name="uq_fin_period_symbol_year_type_doc"),
    )
    op.create_index("ix_financial_periods_symbol_end", "financial_periods", ["company_symbol", "period_end"])

    op.create_table(
        "dividends",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("company_symbol", sa.String(length=24), nullable=False),
        sa.Column("fiscal_year", sa.Integer(), nullable=False),
        sa.Column("dividend_type", sa.String(length=32), nullable=False, server_default="final"),
        sa.Column("dividend_per_share", sa.Numeric(precision=18, scale=6), nullable=False),
        sa.Column("gross_amount_total", sa.Numeric(precision=22, scale=2), nullable=True),
        sa.Column("payout_ratio", sa.Float(), nullable=True),
        sa.Column("currency", sa.String(length=8), nullable=False, server_default="XOF"),
        sa.Column("declaration_date", sa.Date(), nullable=True),
        sa.Column("ex_date", sa.Date(), nullable=True),
        sa.Column("record_date", sa.Date(), nullable=True),
        sa.Column("payment_date", sa.Date(), nullable=True),
        sa.Column("source_id", sa.String(length=36), nullable=False),
        sa.Column("source_document_id", sa.String(length=36), nullable=True),
        sa.Column("quality_flag", sa.String(length=32), nullable=False, server_default="reported"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["source_id"], ["source_registry.id"], name="fk_dividends_source_id_source_registry", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["source_document_id"], ["source_documents.id"], name="fk_dividends_source_document_id_source_documents", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_dividends"),
        sa.UniqueConstraint("company_symbol", "fiscal_year", "dividend_type", "ex_date", "source_document_id", name="uq_dividend_symbol_year_type_ex_doc"),
    )
    op.create_index("ix_dividends_symbol_payment", "dividends", ["company_symbol", "payment_date"])

    op.create_table(
        "corporate_actions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("company_symbol", sa.String(length=24), nullable=False),
        sa.Column("action_type", sa.String(length=64), nullable=False),
        sa.Column("announced_date", sa.Date(), nullable=True),
        sa.Column("effective_date", sa.Date(), nullable=True),
        sa.Column("reference_date", sa.Date(), nullable=True),
        sa.Column("ratio_numerator", sa.Integer(), nullable=True),
        sa.Column("ratio_denominator", sa.Integer(), nullable=True),
        sa.Column("amount", sa.Numeric(precision=18, scale=6), nullable=True),
        sa.Column("currency", sa.String(length=8), nullable=False, server_default="XOF"),
        sa.Column("source_id", sa.String(length=36), nullable=False),
        sa.Column("source_document_id", sa.String(length=36), nullable=True),
        sa.Column("quality_flag", sa.String(length=32), nullable=False, server_default="reported"),
        sa.Column("details_json", sa.JSON(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["source_id"], ["source_registry.id"], name="fk_corporate_actions_source_id_source_registry", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["source_document_id"], ["source_documents.id"], name="fk_corporate_actions_source_document_id_source_documents", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_corporate_actions"),
        sa.UniqueConstraint("company_symbol", "action_type", "effective_date", "source_document_id", name="uq_corp_action_symbol_type_date_doc"),
    )
    op.create_index("ix_corporate_actions_symbol_effective", "corporate_actions", ["company_symbol", "effective_date"])


def downgrade() -> None:
    op.drop_index("ix_corporate_actions_symbol_effective", table_name="corporate_actions")
    op.drop_table("corporate_actions")

    op.drop_index("ix_dividends_symbol_payment", table_name="dividends")
    op.drop_table("dividends")

    op.drop_index("ix_financial_periods_symbol_end", table_name="financial_periods")
    op.drop_table("financial_periods")

    op.drop_index("ix_market_indices_code_date", table_name="market_indices")
    op.drop_table("market_indices")

    op.drop_index("ix_company_aliases_normalized_value", table_name="company_aliases")
    op.drop_table("company_aliases")

    op.drop_column("listed_companies", "investor_relations_url")
    op.drop_column("listed_companies", "website_url")
    op.drop_column("listed_companies", "country")
