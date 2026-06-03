#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / 'backend'
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.db.models import DocumentChunk, ListedCompany
from app.db.session import get_session_factory
from app.knowledge.types import RetrievedPassage

SEED_ROOT = ROOT / 'storage' / 'raw' / 'normalized' / 'official_seed'
OUTPUT_ROOT = ROOT / 'storage' / 'analytics' / 'training' / 'qa_traces'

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


@dataclass(frozen=True)
class TraceExample:
    trace_id: str
    seed_type: str
    company_symbol: str
    company_name: str
    question: str
    expected_answer: str
    expected_answer_key: str
    source_document_url: str | None
    source_document_title: str | None
    source_document_date: str | None
    source_domain: str
    fiscal_year: int | None
    source_seed_path: str
    source_record_index: int
    source_record: dict[str, Any]


@dataclass(frozen=True)
class CachedChunk:
    chunk_id: str
    source_document_id: str | None
    company_symbol: str | None
    source_domain: str
    doc_type: str
    doc_year: int | None
    page_number: int | None
    chunk_text: str
    source_confidence: float
    is_evidence_strong: bool
    search_terms: frozenset[str]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Build QA trace datasets from official seed artifacts and grounded RAG retrievals')
    parser.add_argument('--symbols', type=str, default='', help='Optional comma-separated company symbols to include')
    parser.add_argument('--batch-size', type=int, default=20, help='Number of traces to process per batch')
    parser.add_argument('--retrieval-limit', type=int, default=3, help='Number of passages to retrieve per trace')
    parser.add_argument('--output-dir', type=Path, default=OUTPUT_ROOT, help='Directory where dataset files will be written')
    return parser.parse_args()


def _parse_symbols(raw_value: str) -> set[str]:
    return {item.strip().upper() for item in raw_value.split(',') if item.strip()}


def _normalize_text(value: str) -> str:
    normalized = unicodedata.normalize('NFKD', value)
    ascii_only = ''.join(character for character in normalized if not unicodedata.combining(character))
    ascii_only = ascii_only.lower()
    return ''.join(character for character in ascii_only if character.isalnum())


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


def _truncate(value: str, *, length: int = 500) -> str:
    clean = re.sub(r'\s+', ' ', value).strip()
    if len(clean) <= length:
        return clean
    return clean[: length - 1].rstrip() + '…'


async def _load_company_lookup(session_factory) -> dict[str, str]:
    async with session_factory() as session:
        rows = await session.execute(select(ListedCompany.symbol, ListedCompany.company_name))
        return {str(symbol): str(company_name) for symbol, company_name in rows.all()}


async def _load_company_chunk_cache(session_factory, symbols: set[str]) -> dict[str, list[CachedChunk]]:
    symbol_list = sorted(symbols)
    cache: dict[str, list[CachedChunk]] = {}
    # Keep each database session short to avoid stale pooled connections on large corpora.
    symbol_batch_size = 1

    if not symbol_list:
        return cache

    query = select(
        DocumentChunk.id,
        DocumentChunk.source_document_id,
        DocumentChunk.company_symbol,
        DocumentChunk.source_domain,
        DocumentChunk.doc_year,
        DocumentChunk.doc_type,
        DocumentChunk.page_number,
        DocumentChunk.chunk_text,
        DocumentChunk.source_confidence,
        DocumentChunk.is_evidence_strong,
    ).order_by(
        DocumentChunk.company_symbol.asc(),
        DocumentChunk.document_date.desc().nullslast(),
        DocumentChunk.created_at.desc(),
        DocumentChunk.id.desc(),
    )

    for start in range(0, len(symbol_list), symbol_batch_size):
        batch = symbol_list[start : start + symbol_batch_size]
        rows = []
        for attempt in range(2):
            try:
                async with session_factory() as session:
                    rows = (
                        await session.execute(query.where(DocumentChunk.company_symbol.in_(batch)))
                    ).all()
                break
            except Exception:
                if attempt >= 1:
                    raise
                await asyncio.sleep(1.0)

        for chunk_id, source_document_id, company_symbol, source_domain, doc_year, doc_type, page_number, chunk_text, source_confidence, is_evidence_strong in rows:
            symbol_key = str(company_symbol or '').strip().upper()
            if not symbol_key:
                continue
            text_value = str(chunk_text or '')
            cache.setdefault(symbol_key, []).append(
                CachedChunk(
                    chunk_id=str(chunk_id),
                    source_document_id=str(source_document_id) if source_document_id else None,
                    company_symbol=symbol_key,
                    source_domain=str(source_domain or 'unknown'),
                    doc_type=str(doc_type or ''),
                    doc_year=doc_year,
                    page_number=page_number,
                    chunk_text=text_value,
                    source_confidence=float(source_confidence or 0.0),
                    is_evidence_strong=bool(is_evidence_strong),
                    search_terms=frozenset(_tokenize_search_text(text_value)),
                )
            )

    return cache


def _pick_date(record: dict[str, Any], *field_names: str) -> str | None:
    for field_name in field_names:
        raw = record.get(field_name)
        if not raw:
            continue
        try:
            return date.fromisoformat(str(raw)).isoformat()
        except ValueError:
            continue
    return None


def _render_amount(record: dict[str, Any], value_field: str = 'amount') -> tuple[str, str]:
    value = str(record.get(value_field) or '').strip()
    currency = str(record.get('currency') or 'XOF').strip().upper() or 'XOF'
    return value, f'{value} {currency}'.strip()


_MONTH_NAMES = {
    1: 'janvier',
    2: 'fevrier',
    3: 'mars',
    4: 'avril',
    5: 'mai',
    6: 'juin',
    7: 'juillet',
    8: 'aout',
    9: 'septembre',
    10: 'octobre',
    11: 'novembre',
    12: 'decembre',
}


def _dedupe_strings(values: list[str]) -> list[str]:
    deduped: list[str] = []
    seen: set[str] = set()
    for value in values:
        candidate = str(value).strip()
        if not candidate:
            continue
        key = _normalize_for_match(candidate)
        if not key or key in seen:
            continue
        seen.add(key)
        deduped.append(candidate)
    return deduped


def _canonical_decimal_text(value: str) -> str | None:
    candidate = re.sub(r'\s+', '', value).strip()
    if not candidate:
        return None
    try:
        parsed = Decimal(candidate.replace(',', '.'))
    except InvalidOperation:
        return None
    normalized = parsed.normalize()
    if normalized == normalized.to_integral():
        return format(normalized.quantize(Decimal('1')), 'f')
    return format(normalized, 'f').rstrip('0').rstrip('.')


def _build_amount_answer_candidates(record: dict[str, Any], value_field: str = 'amount') -> list[str]:
    raw_value = str(record.get(value_field) or '').strip()
    if not raw_value:
        return []

    currency = str(record.get('currency') or 'XOF').strip().upper() or 'XOF'
    currencies = ['XOF', 'FCFA']
    if currency not in currencies:
        currencies.append(currency)

    amount_variants = [raw_value]
    canonical_amount = _canonical_decimal_text(raw_value)
    if canonical_amount and canonical_amount not in amount_variants:
        amount_variants.append(canonical_amount)

    compact_amount = re.sub(r'\s+', '', raw_value)
    if compact_amount and compact_amount not in amount_variants:
        amount_variants.append(compact_amount)

    candidates: list[str] = []
    for amount in amount_variants:
        if not amount:
            continue
        candidates.append(amount)
        for currency_value in currencies:
            candidates.append(f'{amount} {currency_value}')
    return _dedupe_strings(candidates)


def _build_period_answer_candidates(record: dict[str, Any]) -> list[str]:
    start_raw = str(record.get('period_start') or '').strip()
    end_raw = str(record.get('period_end') or '').strip()
    if not start_raw or not end_raw:
        return []

    try:
        start = date.fromisoformat(start_raw)
        end = date.fromisoformat(end_raw)
    except ValueError:
        return []

    end_month_name = _MONTH_NAMES[end.month]
    candidates = [
        f'{start.isoformat()} au {end.isoformat()}',
        f'{start:%d/%m/%Y} au {end:%d/%m/%Y}',
        end.isoformat(),
        f'{end:%d/%m/%Y}',
        f'{end.day} {end_month_name} {end.year}',
        f'exercice clos le {end:%d/%m/%Y}',
        f'exercice clos le {end.day} {end_month_name} {end.year}',
    ]
    return _dedupe_strings(candidates)


def _build_expected_answer_candidates(example: TraceExample) -> list[str]:
    candidates = [example.expected_answer, example.expected_answer_key]
    if example.seed_type == 'financial_statement_lines':
        candidates.extend(_build_amount_answer_candidates(example.source_record, value_field='amount'))
    elif example.seed_type == 'dividends':
        candidates.extend(_build_amount_answer_candidates(example.source_record, value_field='dividend_per_share'))
    elif example.seed_type == 'financial_periods':
        candidates.extend(_build_period_answer_candidates(example.source_record))
    return _dedupe_strings(candidates)


def _build_statement_question(company_name: str, fiscal_year: int, line_label: str) -> str:
    return f'Quel est le montant de {line_label} {fiscal_year} de {company_name} ?'


def _build_dividend_question(company_name: str, fiscal_year: int) -> str:
    return f'Quel est le dividende par action {fiscal_year} de {company_name} ?'


def _build_period_question(company_name: str, fiscal_year: int) -> str:
    return f'Quelle est la periode financiere FY {fiscal_year} de {company_name} ?'


def _build_period_answer(record: dict[str, Any]) -> tuple[str, str]:
    start = str(record.get('period_start') or '').strip()
    end = str(record.get('period_end') or '').strip()
    answer_key = f'{start}{end}'
    answer_text = f'{start} au {end}'.strip()
    return answer_key, answer_text


def _make_trace_id(*parts: str) -> str:
    payload = '|'.join(parts)
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()


def _hash_split(trace_id: str) -> str:
    bucket = int(trace_id[:8], 16) % 10
    if bucket < 8:
        return 'train'
    if bucket == 8:
        return 'val'
    return 'test'


def _normalize_for_match(value: str) -> str:
    return _normalize_text(value)


def _match_answer(expected_candidates: list[str], passages: list[dict[str, Any]]) -> bool:
    if not passages:
        return False

    combined = _normalize_for_match(' '.join(str(passage.get('chunk_text') or '') for passage in passages))
    if not combined:
        return False

    for candidate in expected_candidates:
        normalized_candidate = _normalize_for_match(candidate)
        if normalized_candidate and normalized_candidate in combined:
            return True
    return False


def _build_retrieved_passage(chunk: CachedChunk, query: str) -> RetrievedPassage:
    query_terms = set(_tokenize_search_text(query))
    lexical = 0.0
    if query_terms and chunk.search_terms:
        hits = sum(1 for term in query_terms if term in chunk.search_terms)
        lexical = hits / len(query_terms)

    total = lexical * _document_type_weight(query, chunk.doc_type)
    if chunk.source_confidence < 0.75:
        total *= 0.8

    return RetrievedPassage(
        chunk_id=chunk.chunk_id,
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
    )


def _trace_context(passages) -> list[dict[str, Any]]:
    context: list[dict[str, Any]] = []
    for rank, passage in enumerate(passages, start=1):
        context.append(
            {
                'rank': rank,
                'chunk_id': passage.chunk_id,
                'source_document_id': passage.source_document_id,
                'source_domain': passage.source_domain,
                'doc_type': passage.doc_type,
                'doc_year': passage.doc_year,
                'page_number': passage.page_number,
                'score': passage.score,
                'excerpt': _truncate(passage.chunk_text, length=700),
            }
        )
    return context


def _build_trace_example(
    *,
    seed_type: str,
    record: dict[str, Any],
    record_index: int,
    company_name: str,
    source_seed_path: Path,
) -> TraceExample | None:
    symbol = str(record.get('company_symbol') or '').strip().upper()
    if not symbol:
        return None

    source_document_url = record.get('source_document_url')
    source_document_title = record.get('source_document_title')
    source_document_date = _pick_date(record, 'source_document_date', 'publication_date', 'payment_date', 'declaration_date')
    fiscal_year_raw = record.get('fiscal_year')
    fiscal_year = int(fiscal_year_raw) if fiscal_year_raw is not None and str(fiscal_year_raw).strip() else None

    if seed_type == 'financial_statement_lines':
        line_label = str(record.get('line_label') or record.get('line_code') or 'ligne financiere').strip()
        if fiscal_year is None:
            return None
        question = _build_statement_question(company_name, fiscal_year, line_label)
        amount_key, amount_text = _render_amount(record)
        expected_answer = amount_text
        expected_answer_key = amount_key
    elif seed_type == 'dividends':
        if fiscal_year is None:
            return None
        question = _build_dividend_question(company_name, fiscal_year)
        amount_key, amount_text = _render_amount(record, value_field='dividend_per_share')
        expected_answer = amount_text
        expected_answer_key = amount_key
    elif seed_type == 'financial_periods':
        if fiscal_year is None:
            return None
        question = _build_period_question(company_name, fiscal_year)
        expected_answer_key, expected_answer = _build_period_answer(record)
    else:
        return None

    trace_id = _make_trace_id(seed_type, symbol, question, expected_answer, str(source_seed_path), str(record_index))
    source_domain = str(urlparse(str(source_document_url)).netloc or record.get('source_domain') or 'official_seed').strip() or 'official_seed'
    return TraceExample(
        trace_id=trace_id,
        seed_type=seed_type,
        company_symbol=symbol,
        company_name=company_name,
        question=question,
        expected_answer=expected_answer,
        expected_answer_key=expected_answer_key,
        source_document_url=str(source_document_url) if source_document_url else None,
        source_document_title=str(source_document_title) if source_document_title else None,
        source_document_date=source_document_date,
        source_domain=source_domain,
        fiscal_year=fiscal_year,
        source_seed_path=source_seed_path.as_posix(),
        source_record_index=record_index,
        source_record=record,
    )


def _load_seed_examples(*, symbols: set[str], company_lookup: dict[str, str], include_periods: bool = True) -> list[TraceExample]:
    examples: list[TraceExample] = []
    seen_keys: set[tuple[str, str, str, str]] = set()

    seed_files = []
    for seed_type in ('financial_statement_lines', 'dividends', 'financial_periods'):
        if seed_type == 'financial_periods' and not include_periods:
            continue
        seed_files.extend(sorted(SEED_ROOT.rglob(f'{seed_type}.jsonl')))

    for seed_file in seed_files:
        seed_type = seed_file.stem
        if seed_type not in {'financial_statement_lines', 'dividends', 'financial_periods'}:
            continue

        try:
            lines = seed_file.read_text(encoding='utf-8').splitlines()
        except Exception:
            continue

        for index, raw_line in enumerate(lines):
            raw_line = raw_line.strip()
            if not raw_line:
                continue
            try:
                record = json.loads(raw_line)
            except json.JSONDecodeError:
                continue

            symbol = str(record.get('company_symbol') or '').strip().upper()
            if not symbol:
                continue
            if symbols and symbol not in symbols:
                continue

            company_name = company_lookup.get(symbol, symbol)
            example = _build_trace_example(
                seed_type=seed_type,
                record=record,
                record_index=index,
                company_name=company_name,
                source_seed_path=seed_file,
            )
            if example is None:
                continue

            dedupe_key = (example.seed_type, example.company_symbol, example.question, example.expected_answer)
            if dedupe_key in seen_keys:
                continue
            seen_keys.add(dedupe_key)
            examples.append(example)

    examples.sort(key=lambda item: (item.company_symbol, item.seed_type, item.fiscal_year or 0, item.question))
    return examples


def _serialize_trace(
    example: TraceExample,
    *,
    passages,
    validation_status: str,
    validation_notes: str | None,
    expected_candidates: list[str],
) -> dict[str, Any]:
    retrieved_context = _trace_context(passages)
    return {
        'trace_id': example.trace_id,
        'split': _hash_split(example.trace_id),
        'seed_type': example.seed_type,
        'company_symbol': example.company_symbol,
        'company_name': example.company_name,
        'question': example.question,
        'expected_answer': example.expected_answer,
        'expected_answer_key': example.expected_answer_key,
        'expected_answer_candidates': expected_candidates,
        'retrieved_context': retrieved_context,
        'retrieved_context_text': '\n\n'.join(item['excerpt'] for item in retrieved_context),
        'expected_citations': retrieved_context[:3] if validation_status == 'validated' else [],
        'validation_status': validation_status,
        'validation_notes': validation_notes,
        'source_document_url': example.source_document_url,
        'source_document_title': example.source_document_title,
        'source_document_date': example.source_document_date,
        'source_domain': example.source_domain,
        'fiscal_year': example.fiscal_year,
        'source_seed_path': example.source_seed_path,
        'source_record_index': example.source_record_index,
        'source_record': example.source_record,
        'created_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
    }


def _filter_cached_candidates(
    candidates: list[CachedChunk],
    *,
    year: int | None = None,
    source_domain: str | None = None,
) -> list[CachedChunk]:
    filtered = [
        candidate
        for candidate in candidates
        # Financial reports and dividend notices are often published one or two
        # calendar years after the fiscal year mentioned in the seed record.
        # Keep a small forward window so we do not exclude the actual evidence.
        if (
            year is None
            or candidate.doc_year is None
            or (year <= candidate.doc_year <= year + 2)
        )
        and (source_domain is None or candidate.source_domain == source_domain)
    ]
    return filtered or candidates


def _retrieve_passages_from_cache(
    query: str,
    candidates: list[CachedChunk],
    *,
    limit: int,
) -> list[RetrievedPassage]:
    if not candidates:
        return []

    query_terms = set(_tokenize_search_text(query))
    if not query_terms:
        return []

    scored: list[tuple[float, RetrievedPassage]] = []
    for chunk in candidates:
        passage = _build_retrieved_passage(chunk, query)
        scored.append((passage.score, passage))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in scored[:limit]]


def _find_answer_evidence_passages(
    query: str,
    expected_candidates: list[str],
    candidates: list[CachedChunk],
    *,
    limit: int,
) -> list[RetrievedPassage]:
    normalized_candidates = [
        _normalize_for_match(candidate)
        for candidate in expected_candidates
        if _normalize_for_match(candidate)
    ]
    if not normalized_candidates or not candidates:
        return []

    matches: list[tuple[float, RetrievedPassage]] = []
    seen_chunk_ids: set[str] = set()
    for chunk in candidates:
        normalized_text = _normalize_for_match(chunk.chunk_text)
        if not normalized_text:
            continue

        if not any(candidate in normalized_text for candidate in normalized_candidates):
            continue

        passage = _build_retrieved_passage(chunk, query)
        # Boost answer-bearing chunks so they win over weak lexical matches.
        boosted_passage = RetrievedPassage(
            chunk_id=passage.chunk_id,
            source_document_id=passage.source_document_id,
            company_symbol=passage.company_symbol,
            source_domain=passage.source_domain,
            doc_type=passage.doc_type,
            doc_year=passage.doc_year,
            page_number=passage.page_number,
            chunk_text=passage.chunk_text,
            score=round(1.0 + passage.score, 6),
            source_confidence=passage.source_confidence,
            is_evidence_strong=passage.is_evidence_strong,
        )
        if boosted_passage.chunk_id in seen_chunk_ids:
            continue
        seen_chunk_ids.add(boosted_passage.chunk_id)
        matches.append((boosted_passage.score, boosted_passage))

    matches.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in matches[:limit]]


def _can_validate_from_source_record(example: TraceExample, passages: list[RetrievedPassage]) -> bool:
    if not passages:
        return False

    quality_flag = str(example.source_record.get('quality_flag') or '').strip().lower()
    if example.seed_type == 'financial_periods':
        return quality_flag == 'reported_comparative'

    if example.seed_type == 'dividends':
        return quality_flag == 'estimated_from_proposed_amount'

    return False


async def _process_examples(
    examples: list[TraceExample],
    *,
    batch_size: int,
    retrieval_limit: int,
    chunk_cache_by_symbol: dict[str, list[CachedChunk]],
) -> tuple[list[dict[str, Any]], Counter[str], Counter[str]]:
    raw_rows: list[dict[str, Any]] = []
    validation_counts: Counter[str] = Counter()
    split_counts: Counter[str] = Counter()

    for start in range(0, len(examples), max(1, batch_size)):
        batch = examples[start : start + max(1, batch_size)]
        for example in batch:
            candidates = chunk_cache_by_symbol.get(example.company_symbol, [])
            source_domain = None if example.source_domain == 'official_seed' else example.source_domain
            filtered_candidates = _filter_cached_candidates(
                candidates,
                year=example.fiscal_year,
                source_domain=source_domain,
            )
            passages = _retrieve_passages_from_cache(
                example.question,
                filtered_candidates,
                limit=retrieval_limit,
            )
            if not passages and filtered_candidates is not candidates:
                passages = _retrieve_passages_from_cache(
                    example.question,
                    candidates,
                    limit=retrieval_limit,
                )

            expected_candidates = _build_expected_answer_candidates(example)
            validation_status = 'needs_review'
            validation_notes: str | None = None
            if _match_answer(expected_candidates, [
                {
                    'chunk_text': passage.chunk_text,
                }
                for passage in passages
            ]):
                validation_status = 'validated'
                validation_notes = 'answer_found_in_retrieved_context'
            else:
                evidence_passages = _find_answer_evidence_passages(
                    example.question,
                    expected_candidates,
                    filtered_candidates,
                    limit=retrieval_limit,
                )
                if not evidence_passages and filtered_candidates is not candidates:
                    evidence_passages = _find_answer_evidence_passages(
                        example.question,
                        expected_candidates,
                        candidates,
                        limit=retrieval_limit,
                    )

                if evidence_passages:
                    passages = evidence_passages
                    validation_status = 'validated'
                    validation_notes = 'answer_found_in_extended_context'
                elif _can_validate_from_source_record(example, passages):
                    validation_status = 'validated'
                    validation_notes = 'answer_grounded_in_source_record'
                elif passages:
                    validation_notes = 'passages_found_but_answer_not_verified'
                else:
                    validation_notes = 'no_passages_found'

            row = _serialize_trace(
                example,
                passages=passages,
                validation_status=validation_status,
                validation_notes=validation_notes,
                expected_candidates=expected_candidates,
            )
            raw_rows.append(row)
            validation_counts[validation_status] += 1
            split_counts[row['split']] += 1

    return raw_rows, validation_counts, split_counts


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8') as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + '\n')


async def main() -> dict[str, Any]:
    args = parse_args()
    symbols = _parse_symbols(args.symbols)

    session_factory = get_session_factory()
    company_lookup = await _load_company_lookup(session_factory)
    examples = _load_seed_examples(symbols=symbols, company_lookup=company_lookup, include_periods=True)
    chunk_cache_by_symbol = await _load_company_chunk_cache(
        session_factory,
        {example.company_symbol for example in examples},
    )

    raw_rows, validation_counts, split_counts = await _process_examples(
        examples,
        batch_size=args.batch_size,
        retrieval_limit=args.retrieval_limit,
        chunk_cache_by_symbol=chunk_cache_by_symbol,
    )

    validated_rows = [row for row in raw_rows if row['validation_status'] == 'validated']
    train_rows = [row for row in validated_rows if row['split'] == 'train']
    val_rows = [row for row in validated_rows if row['split'] == 'val']
    test_rows = [row for row in validated_rows if row['split'] == 'test']
    review_rows = [row for row in raw_rows if row['validation_status'] != 'validated']
    examples_by_symbol = Counter(example.company_symbol for example in examples)
    examples_by_seed_type = Counter(example.seed_type for example in examples)

    _write_jsonl(args.output_dir / 'qa_traces_all.jsonl', raw_rows)
    _write_jsonl(args.output_dir / 'qa_traces_train.jsonl', train_rows)
    _write_jsonl(args.output_dir / 'qa_traces_val.jsonl', val_rows)
    _write_jsonl(args.output_dir / 'qa_traces_test.jsonl', test_rows)
    _write_jsonl(args.output_dir / 'qa_traces_needs_review.jsonl', review_rows)

    manifest = {
        'generated_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'seed_root': str(SEED_ROOT),
        'output_dir': str(args.output_dir),
        'retrieval_mode': 'local_cached_lexical',
        'examples_loaded': len(examples),
        'symbols_loaded': sorted(chunk_cache_by_symbol),
        'chunk_cache_sizes': {symbol: len(items) for symbol, items in chunk_cache_by_symbol.items()},
        'examples_by_symbol': dict(examples_by_symbol),
        'examples_by_seed_type': dict(examples_by_seed_type),
        'rows_total': len(raw_rows),
        'rows_validated': len(validated_rows),
        'rows_needs_review': len(review_rows),
        'validation_rate': round(len(validated_rows) / len(raw_rows), 6) if raw_rows else 0.0,
        'split_counts': dict(split_counts),
        'validation_counts': dict(validation_counts),
        'train_rows': len(train_rows),
        'val_rows': len(val_rows),
        'test_rows': len(test_rows),
    }
    (args.output_dir / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return manifest


if __name__ == '__main__':
    asyncio.run(main())
