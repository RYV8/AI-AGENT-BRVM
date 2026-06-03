#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from sqlalchemy import and_, or_, select

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / 'backend'
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.core.config import get_settings
from app.db.models import DocumentChunk, DocumentEmbedding
from app.db.session import get_session_factory
from app.knowledge.embeddings import LocalEmbeddingService
from app.knowledge.repository import upsert_chunk_embeddings


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Backfill document embeddings for existing chunks')
    parser.add_argument('--symbols', type=str, default='', help='Optional comma-separated company symbols')
    parser.add_argument('--limit', type=int, default=0, help='Optional chunk limit after filtering')
    parser.add_argument('--batch-size', type=int, default=32, help='Embedding batch size')
    parser.add_argument('--include-existing', action='store_true', help='Re-embed all chunks, not only chunks missing embeddings')
    parser.add_argument('--embedding-backend', choices=['auto', 'hash', 'native'], default='hash', help='Embedding backend to use for generated vectors')
    return parser.parse_args()


def _parse_symbols(raw_value: str) -> list[str]:
    return [item.strip().upper() for item in raw_value.split(',') if item.strip()]


async def main() -> dict[str, object]:
    args = parse_args()
    symbols = _parse_symbols(args.symbols)
    settings = get_settings()
    embedding_service = LocalEmbeddingService(
        model_name=settings.local_embedding_model,
        backend=args.embedding_backend,
    )
    embedding_service.has_native_model()
    embedding_model_name = embedding_service.embedding_model_name

    session_factory = get_session_factory()
    batch_size = max(1, args.batch_size)
    remaining = args.limit if args.limit > 0 else None
    last_created_at = None
    last_id = None
    processed = 0
    batches = 0

    async with session_factory() as session:
        while True:
            query = select(DocumentChunk).order_by(DocumentChunk.created_at.asc(), DocumentChunk.id.asc())
            if not args.include_existing:
                query = (
                    query.outerjoin(
                        DocumentEmbedding,
                        (DocumentEmbedding.chunk_id == DocumentChunk.id)
                        & (DocumentEmbedding.embedding_model == embedding_model_name),
                    )
                    .where(DocumentEmbedding.id.is_(None))
                )
            if symbols:
                query = query.where(DocumentChunk.company_symbol.in_(symbols))
            if last_created_at is not None and last_id is not None:
                query = query.where(
                    or_(
                        DocumentChunk.created_at > last_created_at,
                        and_(DocumentChunk.created_at == last_created_at, DocumentChunk.id > last_id),
                    )
                )

            effective_limit = batch_size if remaining is None else min(batch_size, remaining)
            if effective_limit <= 0:
                break
            query = query.limit(effective_limit)

            batch = list((await session.scalars(query)).all())
            if not batch:
                break

            last_created_at = batch[-1].created_at
            last_id = batch[-1].id
            vectors = embedding_service.embed_texts([chunk.chunk_text or '' for chunk in batch])
            vectors_by_chunk_id = {chunk.id: vector for chunk, vector in zip(batch, vectors, strict=True)}
            processed += await upsert_chunk_embeddings(
                session,
                embedding_model=embedding_model_name,
                vectors_by_chunk_id=vectors_by_chunk_id,
            )
            batches += 1

            if remaining is not None:
                remaining -= len(batch)
                if remaining <= 0:
                    break

    summary = {
        'chunks_seen': processed,
        'chunks_embedded': processed,
        'batches': batches,
        'include_existing': args.include_existing,
        'embedding_model': embedding_model_name,
    }
    print(summary)
    return summary


if __name__ == '__main__':
    asyncio.run(main())
