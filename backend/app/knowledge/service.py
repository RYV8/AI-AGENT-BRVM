from __future__ import annotations

from dataclasses import asdict

from sqlalchemy.ext.asyncio import AsyncSession

from app.knowledge.chunking import chunk_text
from app.knowledge.embeddings import LocalEmbeddingService
from app.knowledge.repository import insert_document_chunks, record_citation, upsert_chunk_embedding
from app.knowledge.retriever import HybridRetriever
from app.knowledge.types import CitationResult, DocumentIngestRequest, SearchFilters


class KnowledgeService:
    def __init__(self, embedding_service: LocalEmbeddingService | None = None) -> None:
        self.embedding_service = embedding_service or LocalEmbeddingService.from_settings()
        self.retriever = HybridRetriever(embedding_service=self.embedding_service)

    async def ingest_document(self, session: AsyncSession, payload: DocumentIngestRequest) -> dict[str, int | str]:
        chunks = chunk_text(
            payload.text_content,
            language=payload.language,
        )
        if not chunks:
            return {"chunks": 0, "embeddings": 0, "model": self.embedding_service.model_name}

        doc_year = payload.document_date.year if payload.document_date else None
        rows = await insert_document_chunks(
            session,
            source_document_id=payload.source_document_id,
            company_symbol=payload.company_symbol,
            source_domain=payload.source_domain,
            doc_year=doc_year,
            doc_type=payload.doc_type,
            document_date=payload.document_date,
            document_checksum=payload.document_checksum,
            source_confidence=payload.source_confidence,
            chunks=chunks,
            metadata=payload.metadata,
        )

        embeddings_written = 0
        for row in rows:
            vector = self.embedding_service.embed_text(row.chunk_text)
            await upsert_chunk_embedding(
                session,
                chunk_id=row.id,
                embedding_model=self.embedding_service.model_name,
                vector=vector,
            )
            embeddings_written += 1

        return {
            "chunks": len(rows),
            "embeddings": embeddings_written,
            "model": self.embedding_service.model_name,
        }

    async def search_cited(
        self,
        session: AsyncSession,
        *,
        query: str,
        filters: SearchFilters,
        persist_citations: bool = True,
    ) -> CitationResult:
        passages = await self.retriever.retrieve(
            session,
            query=query,
            filters=filters,
        )

        if persist_citations:
            for item in passages:
                await record_citation(
                    session,
                    query_text=query,
                    company_symbol=item.company_symbol,
                    chunk_id=item.chunk_id,
                    source_document_id=item.source_document_id,
                    score=item.score,
                )

        return CitationResult(question=query, passages=passages)

    @staticmethod
    def serialize_citation_result(result: CitationResult) -> dict:
        return {
            "question": result.question,
            "passages": [asdict(item) for item in result.passages],
        }
