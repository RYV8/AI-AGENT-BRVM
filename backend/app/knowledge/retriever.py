from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.knowledge.embeddings import LocalEmbeddingService, cosine_similarity
from app.knowledge.repository import get_embedding_for_chunk, list_chunks_for_filters
from app.knowledge.types import RetrievedPassage, SearchFilters


def _lexical_score(query: str, text: str) -> float:
    query_terms = {item.lower() for item in query.split() if len(item.strip()) >= 3}
    if not query_terms:
        return 0.0

    body = text.lower()
    hits = sum(1 for term in query_terms if term in body)
    return hits / len(query_terms)


class HybridRetriever:
    def __init__(self, embedding_service: LocalEmbeddingService) -> None:
        self.embedding_service = embedding_service

    async def retrieve(
        self,
        session: AsyncSession,
        *,
        query: str,
        filters: SearchFilters,
    ) -> list[RetrievedPassage]:
        candidates = await list_chunks_for_filters(
            session,
            company_symbol=filters.company_symbol,
            year=filters.year,
            doc_type=filters.doc_type,
            language=filters.language,
            source_domain=filters.source_domain,
            limit=max(50, filters.limit * 10),
        )
        if not candidates:
            return []

        query_vector = self.embedding_service.embed_text(query)
        scored: list[tuple[float, RetrievedPassage]] = []

        for chunk in candidates:
            lexical = _lexical_score(query, chunk.chunk_text)

            emb = await get_embedding_for_chunk(
                session,
                chunk_id=chunk.id,
                embedding_model=self.embedding_service.model_name,
            )
            vector_score = 0.0
            if emb is not None and isinstance(emb.embedding_vector, list):
                vector_score = cosine_similarity(query_vector, [float(item) for item in emb.embedding_vector])

            total = 0.35 * lexical + 0.65 * vector_score
            if chunk.source_confidence < 0.75:
                total *= 0.8

            scored.append(
                (
                    total,
                    RetrievedPassage(
                        chunk_id=chunk.id,
                        source_document_id=chunk.source_document_id,
                        company_symbol=chunk.company_symbol,
                        source_domain=chunk.source_domain,
                        doc_type=chunk.doc_type,
                        doc_year=chunk.doc_year,
                        page_number=chunk.page_number,
                        chunk_text=chunk.chunk_text,
                        score=round(total, 6),
                        source_confidence=chunk.source_confidence,
                        is_evidence_strong=chunk.is_evidence_strong,
                    ),
                )
            )

        scored.sort(key=lambda item: item[0], reverse=True)
        return [item[1] for item in scored[: filters.limit]]
