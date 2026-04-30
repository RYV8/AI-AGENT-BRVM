from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.llm.factory import build_default_provider_factory
from app.llm.router import build_default_router
from app.sentiment.repository import replace_sentiment_snapshot, upsert_news_articles
from app.sentiment.types import NewsItem, ProcessedNewsItem


POSITIVE_TERMS = {"hausse", "croissance", "record", "progression", "surperformance", "benefice"}
NEGATIVE_TERMS = {"baisse", "chute", "perte", "risque", "alerte", "deficit"}
RELEVANCE_TERMS = {"brvm", "action", "dividende", "resultat", "marche", "bourse", "emetteur"}


def _checksum(title: str, body_text: str) -> str:
    payload = f"{title.strip().lower()}|{body_text.strip().lower()}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _base_relevance(item: NewsItem) -> tuple[str, float]:
    text = f"{item.title} {item.body_text}".lower()
    hits = sum(1 for token in RELEVANCE_TERMS if token in text)
    score = min(1.0, hits / max(1, len(RELEVANCE_TERMS) // 2))
    if item.company_symbol:
        score = min(1.0, score + 0.2)
    label = "relevant" if score >= 0.5 else "noise"
    return label, score


def _base_sentiment(item: NewsItem) -> tuple[str, float]:
    text = f"{item.title} {item.body_text}".lower()
    pos = sum(1 for token in POSITIVE_TERMS if token in text)
    neg = sum(1 for token in NEGATIVE_TERMS if token in text)
    if pos == neg:
        return "neutral", 0.0
    if pos > neg:
        return "positive", min(1.0, (pos - neg) / max(1, pos + neg))
    return "negative", -min(1.0, (neg - pos) / max(1, pos + neg))


async def _llm_refine_ambiguous(
    provider_factory,
    *,
    model,
    title: str,
    body: str,
) -> tuple[str, float, str, float]:
    prompt = (
        "Classify relevance and sentiment for BRVM investment context. "
        "Respond as JSON with keys relevance_label,relevance_score,sentiment_label,sentiment_score. "
        f"Title: {title}\nBody: {body[:1200]}"
    )
    response = await provider_factory.chat_completions(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=120,
        temperature=0.0,
        extra={"response_format": {"type": "json_object"}},
    )
    content = response["choices"][0]["message"]["content"]
    # Best-effort lightweight parse without extra deps.
    content_lower = content.lower()
    relevance_label = "relevant" if "relevant" in content_lower else "noise"
    sentiment_label = "neutral"
    if "negative" in content_lower:
        sentiment_label = "negative"
    elif "positive" in content_lower:
        sentiment_label = "positive"
    relevance_score = 0.6 if relevance_label == "relevant" else 0.3
    sentiment_score = 0.0
    if sentiment_label == "positive":
        sentiment_score = 0.25
    elif sentiment_label == "negative":
        sentiment_score = -0.25
    return relevance_label, relevance_score, sentiment_label, sentiment_score


class SentimentPipeline:
    def __init__(self) -> None:
        self._router = None
        self._provider_factory = None

    def _get_router(self):
        if self._router is not None:
            return self._router
        try:
            self._router = build_default_router()
        except Exception:
            self._router = None
        return self._router

    def _get_provider_factory(self):
        if self._provider_factory is not None:
            return self._provider_factory
        try:
            self._provider_factory = build_default_provider_factory()
        except Exception:
            self._provider_factory = None
        return self._provider_factory

    async def process_news(
        self,
        session: AsyncSession,
        *,
        items: list[NewsItem],
        batch_id: str,
        llm_model_ambiguous: str = "gpt-5.4-mini",
    ) -> dict:
        deduped: list[NewsItem] = []
        seen: set[str] = set()
        for item in items:
            key = _checksum(item.title, item.body_text)
            if key in seen:
                continue
            seen.add(key)
            deduped.append(item)

        processed: list[ProcessedNewsItem] = []
        provider_factory = self._get_provider_factory()
        model_spec = None
        router = self._get_router() if provider_factory is not None else None
        if provider_factory is not None and router is not None:
            candidates = router.fallback_chain("extract_fast")
            model_spec = next((candidate for candidate in candidates if candidate.model_id == llm_model_ambiguous), None)
            if model_spec is None:
                model_spec = candidates[0] if candidates else None

        for item in deduped:
            checksum = _checksum(item.title, item.body_text)
            relevance_label, relevance_score = _base_relevance(item)
            sentiment_label, sentiment_score = _base_sentiment(item)

            ambiguous = abs(sentiment_score) < 0.05 and 0.45 <= relevance_score <= 0.65
            if ambiguous and provider_factory is not None and model_spec is not None:
                try:
                    relevance_label, relevance_score, sentiment_label, sentiment_score = await _llm_refine_ambiguous(
                        provider_factory,
                        model=model_spec,
                        title=item.title,
                        body=item.body_text,
                    )
                except Exception:
                    pass

            processed.append(
                ProcessedNewsItem(
                    title=item.title,
                    body_text=item.body_text,
                    source_url=item.source_url,
                    source_domain=item.source_domain,
                    company_symbol=item.company_symbol,
                    published_at=item.published_at,
                    source_confidence=item.source_confidence,
                    source_classification=item.source_classification,
                    language=item.language,
                    content_checksum=checksum,
                    relevance_label=relevance_label,
                    relevance_score=relevance_score,
                    sentiment_label=sentiment_label,
                    sentiment_score=sentiment_score,
                    is_deduplicated=True,
                    is_relevant=relevance_label == "relevant",
                )
            )

        written = await upsert_news_articles(session, records=processed, batch_id=batch_id)

        by_symbol: dict[str | None, list[ProcessedNewsItem]] = defaultdict(list)
        for row in processed:
            by_symbol[row.company_symbol].append(row)

        snapshots = 0
        for symbol, rows in by_symbol.items():
            relevant = [row for row in rows if row.is_relevant]
            pos = sum(1 for row in relevant if row.sentiment_label == "positive")
            neg = sum(1 for row in relevant if row.sentiment_label == "negative")
            neu = sum(1 for row in relevant if row.sentiment_label == "neutral")
            if relevant:
                score = sum(row.sentiment_score for row in relevant) / len(relevant)
            else:
                score = 0.0

            domain_counts = Counter(row.source_domain for row in relevant)
            confidence = min(1.0, sum(row.source_confidence for row in relevant) / max(1, len(relevant)))

            narrative = (
                f"Lot {batch_id}: {len(relevant)} articles pertinents; "
                f"positifs={pos}, negatifs={neg}, neutres={neu}; score={round(score, 4)}."
            )

            await replace_sentiment_snapshot(
                session,
                snapshot_date=date.today(),
                company_symbol=symbol,
                article_count=len(rows),
                relevant_count=len(relevant),
                positive_count=pos,
                negative_count=neg,
                neutral_count=neu,
                sentiment_score=score,
                confidence_score=confidence,
                narrative_summary=narrative,
                source_mix_json=dict(domain_counts),
            )
            snapshots += 1

        # Market aggregate snapshot (company_symbol=None)
        all_relevant = [row for row in processed if row.is_relevant]
        pos_all = sum(1 for row in all_relevant if row.sentiment_label == "positive")
        neg_all = sum(1 for row in all_relevant if row.sentiment_label == "negative")
        neu_all = sum(1 for row in all_relevant if row.sentiment_label == "neutral")
        score_all = sum(row.sentiment_score for row in all_relevant) / max(1, len(all_relevant))
        confidence_all = min(1.0, sum(row.source_confidence for row in all_relevant) / max(1, len(all_relevant)))
        await replace_sentiment_snapshot(
            session,
            snapshot_date=date.today(),
            company_symbol=None,
            article_count=len(processed),
            relevant_count=len(all_relevant),
            positive_count=pos_all,
            negative_count=neg_all,
            neutral_count=neu_all,
            sentiment_score=score_all,
            confidence_score=confidence_all,
            narrative_summary=(
                f"Lot {batch_id} marche: pertinents={len(all_relevant)}, "
                f"positifs={pos_all}, negatifs={neg_all}, neutres={neu_all}, score={round(score_all, 4)}"
            ),
            source_mix_json=dict(Counter(row.source_domain for row in all_relevant)),
        )

        return {
            "input_items": len(items),
            "deduplicated_items": len(deduped),
            "records_written": written,
            "snapshots_written": snapshots + 1,
            "model_ambiguous": llm_model_ambiguous,
        }
