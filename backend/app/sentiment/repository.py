from __future__ import annotations

from datetime import date

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import NewsArticle, SentimentSnapshot
from app.sentiment.types import ProcessedNewsItem


async def upsert_news_articles(
    session: AsyncSession,
    *,
    records: list[ProcessedNewsItem],
    batch_id: str,
) -> int:
    written = 0

    for item in records:
        existing = await session.scalar(
            select(NewsArticle).where(
                NewsArticle.source_url == item.source_url,
                NewsArticle.content_checksum == item.content_checksum,
            )
        )

        if existing is None:
            row = NewsArticle(
                company_symbol=item.company_symbol,
                source_domain=item.source_domain,
                source_classification=item.source_classification,
                source_confidence=item.source_confidence,
                published_at=item.published_at,
                title=item.title,
                body_text=item.body_text,
                source_url=item.source_url,
                language=item.language,
                content_checksum=item.content_checksum,
                relevance_label=item.relevance_label,
                relevance_score=item.relevance_score,
                sentiment_label=item.sentiment_label,
                sentiment_score=item.sentiment_score,
                is_deduplicated=item.is_deduplicated,
                is_relevant=item.is_relevant,
                batch_id=batch_id,
            )
            session.add(row)
            written += 1
            continue

        existing.company_symbol = item.company_symbol
        existing.source_domain = item.source_domain
        existing.source_classification = item.source_classification
        existing.source_confidence = item.source_confidence
        existing.published_at = item.published_at
        existing.title = item.title
        existing.body_text = item.body_text
        existing.language = item.language
        existing.relevance_label = item.relevance_label
        existing.relevance_score = item.relevance_score
        existing.sentiment_label = item.sentiment_label
        existing.sentiment_score = item.sentiment_score
        existing.is_deduplicated = item.is_deduplicated
        existing.is_relevant = item.is_relevant
        existing.batch_id = batch_id
        written += 1

    await session.commit()
    return written


async def replace_sentiment_snapshot(
    session: AsyncSession,
    *,
    snapshot_date: date,
    company_symbol: str | None,
    article_count: int,
    relevant_count: int,
    positive_count: int,
    negative_count: int,
    neutral_count: int,
    sentiment_score: float,
    confidence_score: float,
    narrative_summary: str,
    source_mix_json: dict,
) -> SentimentSnapshot:
    await session.execute(
        delete(SentimentSnapshot).where(
            SentimentSnapshot.snapshot_date == snapshot_date,
            SentimentSnapshot.company_symbol == company_symbol,
        )
    )

    row = SentimentSnapshot(
        snapshot_date=snapshot_date,
        company_symbol=company_symbol,
        article_count=article_count,
        relevant_count=relevant_count,
        positive_count=positive_count,
        negative_count=negative_count,
        neutral_count=neutral_count,
        sentiment_score=sentiment_score,
        confidence_score=confidence_score,
        narrative_summary=narrative_summary,
        source_mix_json=source_mix_json,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row
