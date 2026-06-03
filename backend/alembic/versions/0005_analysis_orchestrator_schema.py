"""Add analysis orchestrator persistence schema."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0005_analysis_orchestrator"
down_revision = "0004_realtime_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "analysis_runs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("company_symbol", sa.String(length=24), nullable=False),
        sa.Column("mode", sa.String(length=32), nullable=False),
        sa.Column("profile", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="running"),
        sa.Column("prompt_version", sa.String(length=64), nullable=False),
        sa.Column("deterministic_score", sa.Float(), nullable=False),
        sa.Column("deterministic_recommendation", sa.String(length=32), nullable=False),
        sa.Column("deterministic_confidence", sa.Float(), nullable=False),
        sa.Column("data_coverage", sa.Float(), nullable=False),
        sa.Column("caps_json", sa.JSON(), nullable=True),
        sa.Column("red_flags_json", sa.JSON(), nullable=True),
        sa.Column("model_used", sa.String(length=128), nullable=True),
        sa.Column("provider_used", sa.String(length=64), nullable=True),
        sa.Column("llm_latency_ms", sa.Integer(), nullable=True),
        sa.Column("llm_input_tokens", sa.Integer(), nullable=True),
        sa.Column("llm_output_tokens", sa.Integer(), nullable=True),
        sa.Column("llm_estimated_cost_usd", sa.Float(), nullable=True),
        sa.Column("llm_attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("fallback_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("second_opinion_used", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("second_opinion_model", sa.String(length=128), nullable=True),
        sa.Column("second_opinion_json", sa.JSON(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_analysis_runs"),
    )
    op.create_index("ix_analysis_runs_symbol_started", "analysis_runs", ["company_symbol", "started_at"])

    op.create_table(
        "analysis_reports",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("analysis_run_id", sa.String(length=36), nullable=False),
        sa.Column("company_symbol", sa.String(length=24), nullable=False),
        sa.Column("report_json", sa.JSON(), nullable=False),
        sa.Column("markdown_report", sa.Text(), nullable=False),
        sa.Column("recommendation", sa.String(length=32), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("model_used", sa.String(length=128), nullable=True),
        sa.Column("provider_used", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["analysis_run_id"], ["analysis_runs.id"], name="fk_analysis_reports_analysis_run_id_analysis_runs", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_analysis_reports"),
        sa.UniqueConstraint("analysis_run_id", name="uq_analysis_reports_run"),
    )

    op.create_table(
        "analysis_citations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("analysis_run_id", sa.String(length=36), nullable=False),
        sa.Column("citation_rank", sa.Integer(), nullable=False),
        sa.Column("citation_id", sa.String(length=64), nullable=False),
        sa.Column("source_document_id", sa.String(length=36), nullable=True),
        sa.Column("chunk_id", sa.String(length=36), nullable=True),
        sa.Column("source_domain", sa.String(length=255), nullable=False),
        sa.Column("doc_type", sa.String(length=64), nullable=True),
        sa.Column("doc_year", sa.Integer(), nullable=True),
        sa.Column("excerpt", sa.Text(), nullable=False),
        sa.Column("score", sa.Float(), nullable=True),
        sa.Column("evidence_type", sa.String(length=32), nullable=False, server_default="internal_rag"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["analysis_run_id"], ["analysis_runs.id"], name="fk_analysis_citations_analysis_run_id_analysis_runs", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_document_id"], ["source_documents.id"], name="fk_analysis_citations_source_document_id_source_documents", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["chunk_id"], ["document_chunks.id"], name="fk_analysis_citations_chunk_id_document_chunks", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_analysis_citations"),
        sa.UniqueConstraint("analysis_run_id", "citation_rank", name="uq_analysis_citations_run_rank"),
    )
    op.create_index("ix_analysis_citations_run_rank", "analysis_citations", ["analysis_run_id", "citation_rank"])


def downgrade() -> None:
    op.drop_index("ix_analysis_citations_run_rank", table_name="analysis_citations")
    op.drop_table("analysis_citations")

    op.drop_table("analysis_reports")

    op.drop_index("ix_analysis_runs_symbol_started", table_name="analysis_runs")
    op.drop_table("analysis_runs")
