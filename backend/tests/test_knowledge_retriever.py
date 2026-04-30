from __future__ import annotations

from datetime import date

from app.db.base import Base
from app.knowledge.embeddings import LocalEmbeddingService
from app.knowledge.service import KnowledgeService
from app.knowledge.types import DocumentIngestRequest, SearchFilters


async def test_hybrid_retriever_filters_by_symbol_and_year(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with sqlite_async_session_factory() as session:
        service = KnowledgeService(embedding_backend="hash")
        await service.ingest_document(
            session,
            DocumentIngestRequest(
                source_document_id=None,
                company_symbol="SNTS",
                source_domain="brvm.org",
                doc_type="annual_report",
                document_date=date(2024, 12, 31),
                document_checksum="abc",
                source_confidence=0.95,
                text_content=" ".join(["Sonatel", "croissance", "resultat", "BRVM"] * 400),
            ),
        )
        await service.ingest_document(
            session,
            DocumentIngestRequest(
                source_document_id=None,
                company_symbol="BOAB",
                source_domain="brvm.org",
                doc_type="annual_report",
                document_date=date(2023, 12, 31),
                document_checksum="def",
                source_confidence=0.95,
                text_content=" ".join(["BOA", "liquidite", "resultat"] * 400),
            ),
        )

        result = await service.search_cited(
            session,
            query="resultat Sonatel BRVM",
            filters=SearchFilters(company_symbol="SNTS", year=2024, limit=3),
            persist_citations=False,
        )

        assert len(result.passages) >= 1
        assert all(p.company_symbol == "SNTS" for p in result.passages)
        assert all(p.doc_year == 2024 for p in result.passages)


async def test_hybrid_retriever_preserves_page_number_with_page_texts(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with sqlite_async_session_factory() as session:
        service = KnowledgeService(embedding_backend="hash")
        await service.ingest_document(
            session,
            DocumentIngestRequest(
                source_document_id="doc-snts-pages",
                company_symbol="SNTS",
                source_domain="emitteurs",
                doc_type="annual_report",
                document_date=date(2024, 12, 31),
                document_checksum="pages",
                source_confidence=0.95,
                text_content="",
                page_texts=[
                    " ".join(["Sonatel", "introduction", "marche"] * 250),
                    " ".join(["dividende", "2024", "1655"] * 250),
                ],
            ),
        )

        result = await service.search_cited(
            session,
            query="dividende 2024 1655",
            filters=SearchFilters(company_symbol="SNTS", year=2024, limit=2),
            persist_citations=False,
        )

        assert len(result.passages) >= 1
        assert result.passages[0].page_number == 2


async def test_hybrid_retriever_prefers_lexical_matches_when_embeddings_fallback(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    embedding_service = LocalEmbeddingService(model_name="missing-local-model")

    async with sqlite_async_session_factory() as session:
        service = KnowledgeService(embedding_service=embedding_service)
        await service.ingest_document(
            session,
            DocumentIngestRequest(
                source_document_id="doc-safc-hit",
                company_symbol="SAFC",
                source_domain="richbourse.com",
                doc_type="activity_report",
                document_date=date(2025, 7, 3),
                document_checksum="safc-hit",
                source_confidence=0.95,
                text_content=" ".join(["Alios", "Finance", "Produit", "Net", "Bancaire", "2024"] * 220),
            ),
        )
        await service.ingest_document(
            session,
            DocumentIngestRequest(
                source_document_id="doc-safc-miss",
                company_symbol="SAFC",
                source_domain="richbourse.com",
                doc_type="activity_report",
                document_date=date(2025, 7, 3),
                document_checksum="safc-miss",
                source_confidence=0.95,
                text_content=" ".join(["portefeuille", "recouvrement", "structure", "prudentiel"] * 260),
            ),
        )

        result = await service.search_cited(
            session,
            query="Produit Net Bancaire 2024 Alios Finance",
            filters=SearchFilters(company_symbol="SAFC", year=2025, limit=2),
            persist_citations=False,
        )

        assert len(result.passages) == 2
        assert result.passages[0].source_document_id == "doc-safc-hit"
        assert "Produit" in result.passages[0].chunk_text


async def test_hybrid_retriever_prefers_company_financial_notice_over_generic_market_bulletin(
    sqlite_async_session_factory,
) -> None:
    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    embedding_service = LocalEmbeddingService(model_name="missing-local-model")

    async with sqlite_async_session_factory() as session:
        service = KnowledgeService(embedding_service=embedding_service)
        await service.ingest_document(
            session,
            DocumentIngestRequest(
                source_document_id="doc-cfac-bulletin",
                company_symbol="CFAC",
                source_domain="africabourse.com",
                doc_type="secondary_financial_notice",
                document_date=date(2025, 5, 16),
                document_checksum="cfac-bulletin",
                source_confidence=0.7,
                text_content=" ".join(["CFAO", "Motors", "2024", "resultat", "net", "paiement", "dividende"] * 220),
            ),
        )
        await service.ingest_document(
            session,
            DocumentIngestRequest(
                source_document_id="doc-cfac-report",
                company_symbol="CFAC",
                source_domain="richbourse.com",
                doc_type="secondary_publication_notice",
                document_date=date(2025, 5, 16),
                document_checksum="cfac-report",
                source_confidence=0.7,
                text_content=" ".join(["CFAO", "Motors", "2024", "compte", "resultat", "net", "syscohada"] * 220),
            ),
        )

        result = await service.search_cited(
            session,
            query="Quel est le resultat net 2024 de CFAO Motors CI ?",
            filters=SearchFilters(company_symbol="CFAC", limit=2),
            persist_citations=False,
        )

        assert len(result.passages) == 2
        assert result.passages[0].source_document_id == "doc-cfac-report"
        assert result.passages[0].doc_type == "secondary_publication_notice"
