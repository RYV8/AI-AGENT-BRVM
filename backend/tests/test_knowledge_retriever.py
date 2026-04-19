from __future__ import annotations

from datetime import date

from app.db.base import Base
from app.knowledge.service import KnowledgeService
from app.knowledge.types import DocumentIngestRequest, SearchFilters


async def test_hybrid_retriever_filters_by_symbol_and_year(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with sqlite_async_session_factory() as session:
        service = KnowledgeService()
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
