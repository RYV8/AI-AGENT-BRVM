from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class ChunkingConfig:
    min_tokens: int = 500
    max_tokens: int = 900
    overlap_tokens: int = 100


@dataclass(frozen=True)
class ChunkRecord:
    chunk_index: int
    chunk_text: str
    token_count: int
    page_number: int | None
    language: str


@dataclass(frozen=True)
class DocumentIngestRequest:
    source_document_id: str | None
    company_symbol: str | None
    source_domain: str
    doc_type: str
    document_date: date | None
    document_checksum: str | None
    source_confidence: float
    text_content: str
    page_texts: list[str] | None = None
    language: str = "fr"
    metadata: dict | None = None


@dataclass(frozen=True)
class SearchFilters:
    company_symbol: str | None = None
    year: int | None = None
    doc_type: str | None = None
    language: str | None = None
    source_domain: str | None = None
    limit: int = 5


@dataclass(frozen=True)
class RetrievedPassage:
    chunk_id: str
    source_document_id: str | None
    company_symbol: str | None
    source_domain: str
    doc_type: str
    doc_year: int | None
    page_number: int | None
    chunk_text: str
    score: float
    source_confidence: float
    is_evidence_strong: bool


@dataclass(frozen=True)
class CitationResult:
    question: str
    passages: list[RetrievedPassage]
