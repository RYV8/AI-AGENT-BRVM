from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class NewsItem:
    title: str
    body_text: str
    source_url: str
    source_domain: str
    company_symbol: str | None
    published_at: datetime | None
    source_confidence: float
    source_classification: str = "news"
    language: str = "fr"


@dataclass(frozen=True)
class ProcessedNewsItem:
    title: str
    body_text: str
    source_url: str
    source_domain: str
    company_symbol: str | None
    published_at: datetime | None
    source_confidence: float
    source_classification: str
    language: str
    content_checksum: str
    relevance_label: str
    relevance_score: float
    sentiment_label: str
    sentiment_score: float
    is_deduplicated: bool
    is_relevant: bool
