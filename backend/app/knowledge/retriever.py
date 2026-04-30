from __future__ import annotations

import re
import unicodedata

from sqlalchemy.ext.asyncio import AsyncSession

from app.knowledge.embeddings import LocalEmbeddingService, cosine_similarity
from app.knowledge.repository import get_embedding_for_chunk, list_chunks_for_filters
from app.knowledge.types import RetrievedPassage, SearchFilters


SEARCH_STOPWORDS = {
    'aux',
    'avec',
    'ces',
    'cette',
    'dans',
    'des',
    'du',
    'elle',
    'est',
    'les',
    'leur',
    'leurs',
    'pour',
    'quel',
    'quelle',
    'quelles',
    'quels',
    'sur',
    'une',
}
FINANCIAL_INTENT_TERMS = {'actif', 'bancaire', 'bilan', 'capitaux', 'chiffre', 'net', 'produit', 'propres', 'resultat'}
DIVIDEND_INTENT_TERMS = {'action', 'brut', 'dividende', 'paiement'}


def _normalize_search_text(value: str) -> str:
    normalized = unicodedata.normalize('NFKD', value)
    ascii_only = ''.join(character for character in normalized if not unicodedata.combining(character))
    return ascii_only.lower()


def _tokenize_search_text(value: str) -> list[str]:
    return [
        token
        for token in re.findall(r'[a-z0-9]+', _normalize_search_text(value))
        if len(token) >= 3 and token not in SEARCH_STOPWORDS
    ]


def _lexical_score(query: str, text: str) -> float:
    query_terms = set(_tokenize_search_text(query))
    if not query_terms:
        return 0.0

    body_terms = set(_tokenize_search_text(text))
    if not body_terms:
        return 0.0

    hits = sum(1 for term in query_terms if term in body_terms)
    return hits / len(query_terms)


def _document_type_weight(query: str, doc_type: str) -> float:
    query_terms = set(_tokenize_search_text(query))
    normalized_doc_type = doc_type.lower()

    if query_terms & DIVIDEND_INTENT_TERMS:
        if 'dividend' in normalized_doc_type:
            return 1.15
        if 'financial' in normalized_doc_type:
            return 1.05
        return 1.0

    if query_terms & FINANCIAL_INTENT_TERMS:
        if 'dividend' in normalized_doc_type:
            return 0.65
        if normalized_doc_type == 'financial_report':
            return 1.2
        if normalized_doc_type == 'issuer_site_publication':
            return 1.15
        if normalized_doc_type == 'secondary_publication_notice':
            return 1.08
        if normalized_doc_type == 'secondary_financial_notice':
            return 0.92
        if normalized_doc_type == 'secondary_bulletin_notice':
            return 0.88
        if 'report' in normalized_doc_type or 'publication' in normalized_doc_type:
            return 1.05

    return 1.0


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
            # Use a broader chunk pool before scoring so large recent bulletins do not
            # crowd out smaller but more relevant financial documents.
            limit=max(250, filters.limit * 80),
        )
        if not candidates:
            return []

        native_embeddings_available = self.embedding_service.has_native_model()
        query_vector = self.embedding_service.embed_text(query) if native_embeddings_available else []
        scored: list[tuple[float, RetrievedPassage]] = []

        for chunk in candidates:
            lexical = _lexical_score(query, chunk.chunk_text)

            vector_score = 0.0
            if native_embeddings_available:
                emb = await get_embedding_for_chunk(
                    session,
                    chunk_id=chunk.id,
                    embedding_model=self.embedding_service.model_name,
                )
                if emb is not None and isinstance(emb.embedding_vector, list):
                    vector_score = cosine_similarity(query_vector, [float(item) for item in emb.embedding_vector])

            total = lexical if not native_embeddings_available else (0.35 * lexical + 0.65 * vector_score)
            total *= _document_type_weight(query, chunk.doc_type)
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
