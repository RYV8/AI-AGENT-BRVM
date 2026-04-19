"""Add knowledge, embeddings, citations and sentiment schema."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0003_knowledge_sentiment_schema"
down_revision = "0002_ingestion_analytics_schema"
branch_labels = None
depends_on = None


def _embedding_column() -> sa.Column:
    bind = op.get_bind()
    has_vector_extension = False
    if bind is not None:
        try:
            has_vector_extension = bool(
                bind.execute(sa.text("SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector')")).scalar()
            )
        except Exception:
            has_vector_extension = False

    if not has_vector_extension:
        return sa.Column("embedding_vector", sa.JSON(), nullable=False)

    try:
        from pgvector.sqlalchemy import Vector

        return sa.Column("embedding_vector", Vector(1024), nullable=False)
    except Exception:
        return sa.Column("embedding_vector", sa.JSON(), nullable=False)


def upgrade() -> None:
    op.create_table(
        "document_chunks",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("source_document_id", sa.String(length=36), nullable=True),
        sa.Column("company_symbol", sa.String(length=24), nullable=True),
        sa.Column("source_domain", sa.String(length=255), nullable=False),
        sa.Column("doc_year", sa.Integer(), nullable=True),
        sa.Column("doc_type", sa.String(length=64), nullable=False),
        sa.Column("language", sa.String(length=12), nullable=False, server_default="fr"),
        sa.Column("page_number", sa.Integer(), nullable=True),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("token_count", sa.Integer(), nullable=False),
        sa.Column("chunk_text", sa.Text(), nullable=False),
        sa.Column("chunk_checksum", sa.String(length=64), nullable=False),
        sa.Column("document_checksum", sa.String(length=64), nullable=True),
        sa.Column("document_date", sa.Date(), nullable=True),
        sa.Column("source_confidence", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column("is_evidence_strong", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["source_document_id"], ["source_documents.id"], name="fk_document_chunks_source_document_id_source_documents"),
        sa.PrimaryKeyConstraint("id", name="pk_document_chunks"),
        sa.UniqueConstraint("source_document_id", "chunk_index", "page_number", name="uq_doc_chunk_doc_chunk_page"),
    )
    op.create_index("ix_document_chunks_symbol_year", "document_chunks", ["company_symbol", "doc_year"])

    op.create_table(
        "document_embeddings",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("chunk_id", sa.String(length=36), nullable=False),
        sa.Column("embedding_model", sa.String(length=128), nullable=False, server_default="BAAI/bge-m3"),
        sa.Column("embedding_dim", sa.Integer(), nullable=False, server_default="1024"),
        _embedding_column(),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["chunk_id"], ["document_chunks.id"], name="fk_document_embeddings_chunk_id_document_chunks", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_document_embeddings"),
        sa.UniqueConstraint("chunk_id", "embedding_model", name="uq_doc_embedding_chunk_model"),
    )
    op.create_index("ix_document_embeddings_model", "document_embeddings", ["embedding_model"])

    op.create_table(
        "citation_records",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("query_text", sa.Text(), nullable=False),
        sa.Column("company_symbol", sa.String(length=24), nullable=True),
        sa.Column("chunk_id", sa.String(length=36), nullable=True),
        sa.Column("source_document_id", sa.String(length=36), nullable=True),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["chunk_id"], ["document_chunks.id"], name="fk_citation_records_chunk_id_document_chunks"),
        sa.ForeignKeyConstraint(["source_document_id"], ["source_documents.id"], name="fk_citation_records_source_document_id_source_documents"),
        sa.PrimaryKeyConstraint("id", name="pk_citation_records"),
    )
    op.create_index("ix_citation_records_symbol_created", "citation_records", ["company_symbol", "created_at"])

    op.create_table(
        "news_articles",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("company_symbol", sa.String(length=24), nullable=True),
        sa.Column("source_domain", sa.String(length=255), nullable=False),
        sa.Column("source_classification", sa.String(length=32), nullable=False, server_default="news"),
        sa.Column("source_confidence", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("body_text", sa.Text(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("language", sa.String(length=12), nullable=False, server_default="fr"),
        sa.Column("content_checksum", sa.String(length=64), nullable=False),
        sa.Column("relevance_label", sa.String(length=32), nullable=False, server_default="unknown"),
        sa.Column("relevance_score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("sentiment_label", sa.String(length=16), nullable=False, server_default="neutral"),
        sa.Column("sentiment_score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("is_deduplicated", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("is_relevant", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("batch_id", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id", name="pk_news_articles"),
        sa.UniqueConstraint("source_url", "content_checksum", name="uq_news_url_checksum"),
    )
    op.create_index("ix_news_articles_symbol_published", "news_articles", ["company_symbol", "published_at"])

    op.create_table(
        "sentiment_snapshots",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("snapshot_date", sa.Date(), nullable=False),
        sa.Column("company_symbol", sa.String(length=24), nullable=True),
        sa.Column("article_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("relevant_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("positive_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("negative_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("neutral_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("sentiment_score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("narrative_summary", sa.Text(), nullable=True),
        sa.Column("source_mix_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id", name="pk_sentiment_snapshots"),
        sa.UniqueConstraint("snapshot_date", "company_symbol", name="uq_sentiment_snapshot_date_symbol"),
    )
    op.create_index("ix_sentiment_snapshots_date", "sentiment_snapshots", ["snapshot_date"])


def downgrade() -> None:
    op.drop_index("ix_sentiment_snapshots_date", table_name="sentiment_snapshots")
    op.drop_table("sentiment_snapshots")

    op.drop_index("ix_news_articles_symbol_published", table_name="news_articles")
    op.drop_table("news_articles")

    op.drop_index("ix_citation_records_symbol_created", table_name="citation_records")
    op.drop_table("citation_records")

    op.drop_index("ix_document_embeddings_model", table_name="document_embeddings")
    op.drop_table("document_embeddings")

    op.drop_index("ix_document_chunks_symbol_year", table_name="document_chunks")
    op.drop_table("document_chunks")
