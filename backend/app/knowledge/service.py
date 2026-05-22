from __future__ import annotations

from dataclasses import asdict

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.knowledge.chunking import chunk_text
from app.knowledge.embeddings import LocalEmbeddingService
from app.knowledge.repository import insert_document_chunks, record_citation, upsert_chunk_embeddings
from app.knowledge.retriever import HybridRetriever
from app.knowledge.types import CitationResult, DocumentIngestRequest, SearchFilters


class KnowledgeService:
    def __init__(
        self,
        embedding_service: LocalEmbeddingService | None = None,
        *,
        settings: Settings | None = None,
        embedding_backend: str | None = None,
    ) -> None:
        current = settings or get_settings()
        if embedding_service is None:
            if embedding_backend is not None:
                embedding_service = LocalEmbeddingService(
                    model_name=current.local_embedding_model,
                    backend=embedding_backend,
                )
            else:
                embedding_service = LocalEmbeddingService.from_settings(current)
        self.embedding_service = embedding_service
        self.retriever = HybridRetriever(embedding_service=self.embedding_service)

    @staticmethod
    def _chunk_payload(payload: DocumentIngestRequest):
        if payload.page_texts:
            rows = []
            chunk_index_offset = 0
            for page_number, page_text in enumerate(payload.page_texts, start=1):
                page_chunks = chunk_text(
                    page_text,
                    language=payload.language,
                    page_number=page_number,
                )
                for chunk in page_chunks:
                    rows.append(
                        chunk.__class__(
                            chunk_index=chunk.chunk_index + chunk_index_offset,
                            chunk_text=chunk.chunk_text,
                            token_count=chunk.token_count,
                            page_number=chunk.page_number,
                            language=chunk.language,
                        )
                    )
                chunk_index_offset += len(page_chunks)
            return rows

        return chunk_text(
            payload.text_content,
            language=payload.language,
        )

    async def ingest_document(
        self,
        session: AsyncSession,
        payload: DocumentIngestRequest,
        *,
        replace_existing_chunks: bool = False,
    ) -> dict[str, int | str]:
        chunks = self._chunk_payload(payload)
        if not chunks:
            if replace_existing_chunks and payload.source_document_id is not None:
                await insert_document_chunks(
                    session,
                    source_document_id=payload.source_document_id,
                    company_symbol=payload.company_symbol,
                    source_domain=payload.source_domain,
                    doc_year=payload.document_date.year if payload.document_date else None,
                    doc_type=payload.doc_type,
                    document_date=payload.document_date,
                    document_checksum=payload.document_checksum,
                    source_confidence=payload.source_confidence,
                    chunks=[],
                    metadata=payload.metadata,
                    replace_existing_chunks=True,
                )
            return {"chunks": 0, "embeddings": 0, "model": self.embedding_service.embedding_model_name}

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
            replace_existing_chunks=replace_existing_chunks,
        )

        embeddings_written = await upsert_chunk_embeddings(
            session,
            embedding_model=self.embedding_service.embedding_model_name,
            vectors_by_chunk_id={
                row.id: self.embedding_service.embed_text(row.chunk_text)
                for row in rows
            },
        )

        return {
            "chunks": len(rows),
            "embeddings": embeddings_written,
            "model": self.embedding_service.embedding_model_name,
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
