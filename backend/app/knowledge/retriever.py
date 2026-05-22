from __future__ import annotations

import re
import unicodedata

from sqlalchemy.ext.asyncio import AsyncSession

from app.knowledge.embeddings import LocalEmbeddingService, cosine_similarity
from app.knowledge.repository import list_chunks_for_filters, list_embeddings_for_chunks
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
    'sont',
    'une',
}
FINANCIAL_INTENT_TERMS = {'actif', 'bancaire', 'bilan', 'capitaux', 'chiffre', 'net', 'produit', 'propres', 'resultat'}
DIVIDEND_INTENT_TERMS = {'action', 'brut', 'dividende', 'paiement'}
YEAR_PATTERN = re.compile(r'\b(19\d{2}|20\d{2})\b')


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


def _query_bigrams(query: str) -> list[str]:
    tokens = _tokenize_search_text(query)
    phrases = [f'{left} {right}' for left, right in zip(tokens, tokens[1:]) if left != right]
    return list(dict.fromkeys(phrases))


def _query_years(query: str) -> set[int]:
    return {int(year) for year in YEAR_PATTERN.findall(query)}


def _lexical_score(query: str, text: str) -> float:
    query_terms = set(_tokenize_search_text(query))
    if not query_terms:
        return 0.0

    body_terms = set(_tokenize_search_text(text))
    if not body_terms:
        return 0.0

    hits = sum(1 for term in query_terms if term in body_terms)
    return hits / len(query_terms)


def _phrase_bonus(query: str, text: str) -> float:
    normalized_text = _normalize_search_text(text)
    bonus = 0.0
    for phrase in _query_bigrams(query):
        if phrase in normalized_text:
            bonus += 0.12
    return min(bonus, 0.36)


def _year_bonus(query: str, chunk_text: str, doc_year: int | None) -> float:
    query_years = _query_years(query)
    if not query_years:
        return 0.0

    normalized_text = _normalize_search_text(chunk_text)
    bonus = 0.0
    if doc_year is not None and doc_year in query_years:
        bonus += 0.12
    if any(str(year) in normalized_text for year in query_years):
        bonus += 0.08
    return min(bonus, 0.2)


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
        native_embeddings_available = self.embedding_service.has_native_model()
        embedding_model = self.embedding_service.embedding_model_name
        query_vector = self.embedding_service.embed_text(query) if native_embeddings_available else []

        candidates = await list_chunks_for_filters(
            session,
            company_symbol=filters.company_symbol,
            year=filters.year,
            doc_type=filters.doc_type,
            language=filters.language,
            source_domain=filters.source_domain,
            # Use a broader chunk pool before scoring so large recent bulletins do not
            # crowd out smaller but more relevant financial documents.
            limit=max(120, filters.limit * 40),
        )
        if not candidates:
            return []

        candidate_rows: list[tuple[float, float, float, float, float, float, RetrievedPassage]] = []
        for chunk in candidates:
            lexical = _lexical_score(query, chunk.chunk_text)
            phrase_bonus = _phrase_bonus(query, chunk.chunk_text)
            year_bonus = _year_bonus(query, chunk.chunk_text, chunk.doc_year)
            doc_type_weight = _document_type_weight(query, chunk.doc_type)
            confidence_factor = 0.8 if chunk.source_confidence < 0.75 else 1.0
            rank_score = (lexical + phrase_bonus + year_bonus) * doc_type_weight * confidence_factor
            candidate_rows.append(
                (
                    rank_score,
                    lexical,
                    phrase_bonus,
                    year_bonus,
                    doc_type_weight,
                    confidence_factor,
                    RetrievedPassage(
                        chunk_id=chunk.id,
                        source_document_id=chunk.source_document_id,
                        company_symbol=chunk.company_symbol,
                        source_domain=chunk.source_domain,
                        doc_type=chunk.doc_type,
                        doc_year=chunk.doc_year,
                        page_number=chunk.page_number,
                        chunk_text=chunk.chunk_text,
                        score=0.0,
                        source_confidence=chunk.source_confidence,
                        is_evidence_strong=chunk.is_evidence_strong,
                    ),
                )
            )

        shortlist = candidate_rows
        embeddings_by_chunk_id: dict[str, list[float]] = {}
        if native_embeddings_available:
            shortlist_size = min(len(candidate_rows), max(40, filters.limit * 12))
            shortlist = sorted(candidate_rows, key=lambda item: item[0], reverse=True)[:shortlist_size]
            embeddings_by_chunk_id = await list_embeddings_for_chunks(
                session,
                chunk_ids=[item[6].chunk_id for item in shortlist],
                embedding_model=embedding_model,
            )

        scored: list[tuple[float, float, RetrievedPassage]] = []

        for _, lexical, phrase_bonus, year_bonus, doc_type_weight, confidence_factor, passage in shortlist:
            vector_score = 0.0
            if native_embeddings_available:
                emb = embeddings_by_chunk_id.get(passage.chunk_id)
                if emb is not None:
                    vector_score = cosine_similarity(query_vector, emb)

            content_total = lexical if not native_embeddings_available else (0.35 * lexical + 0.65 * vector_score)
            total = (content_total + phrase_bonus + year_bonus) * doc_type_weight * confidence_factor

            scored.append(
                (
                    total,
                    phrase_bonus,
                    RetrievedPassage(
                        chunk_id=passage.chunk_id,
                        source_document_id=passage.source_document_id,
                        company_symbol=passage.company_symbol,
                        source_domain=passage.source_domain,
                        doc_type=passage.doc_type,
                        doc_year=passage.doc_year,
                        page_number=passage.page_number,
                        chunk_text=passage.chunk_text,
                        score=round(total, 6),
                        source_confidence=passage.source_confidence,
                        is_evidence_strong=passage.is_evidence_strong,
                    ),
                )
            )

        scored.sort(key=lambda item: item[0], reverse=True)
        selected = scored[: filters.limit]

        if selected and any(item[1] > 0.0 for item in scored):
            if not any(item[1] > 0.0 for item in selected):
                phrase_matches = [item for item in scored if item[1] > 0.0]
                phrase_matches.sort(key=lambda item: (item[0], item[1]), reverse=True)
                promoted = phrase_matches[0]
                selected = selected[:-1] + [promoted]
                selected.sort(key=lambda item: item[0], reverse=True)

        return [item[2] for item in selected]
