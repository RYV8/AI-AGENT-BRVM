from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select

from app.db.base import Base
from app.db.models import NewsArticle, SentimentSnapshot
from app.sentiment.pipeline import SentimentPipeline
from app.sentiment.types import NewsItem


async def test_sentiment_pipeline_deduplicates_and_writes_snapshots(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    now = datetime.now(timezone.utc)
    items = [
        NewsItem(
            title="Sonatel en forte croissance sur la BRVM",
            body_text="La croissance et le benefice progressent.",
            source_url="https://jeuneafrique.com/a1",
            source_domain="jeuneafrique.com",
            company_symbol="SNTS",
            published_at=now,
            source_confidence=0.5,
        ),
        NewsItem(
            title="Sonatel en forte croissance sur la BRVM",
            body_text="La croissance et le benefice progressent.",
            source_url="https://jeuneafrique.com/a1",
            source_domain="jeuneafrique.com",
            company_symbol="SNTS",
            published_at=now,
            source_confidence=0.5,
        ),
    ]

    async with sqlite_async_session_factory() as session:
        result = await SentimentPipeline().process_news(session, items=items, batch_id="batch-001")

        assert result["input_items"] == 2
        assert result["deduplicated_items"] == 1

        articles = (await session.scalars(select(NewsArticle))).all()
        snapshots = (await session.scalars(select(SentimentSnapshot))).all()
        assert len(articles) == 1
        # one for SNTS + one market aggregate (None symbol)
        assert len(snapshots) == 2
