from __future__ import annotations

import hashlib
from datetime import date

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import CitationRecord, DocumentChunk, DocumentEmbedding
from app.knowledge.types import ChunkRecord


async def insert_document_chunks(
    session: AsyncSession,
    *,
    source_document_id: str | None,
    company_symbol: str | None,
    source_domain: str,
    doc_year: int | None,
    doc_type: str,
    document_date: date | None,
    document_checksum: str | None,
    source_confidence: float,
    chunks: list[ChunkRecord],
    metadata: dict | None = None,
    replace_existing_chunks: bool = False,
) -> list[DocumentChunk]:
    rows: list[DocumentChunk] = []
    if source_document_id is not None and replace_existing_chunks:
        # Citations are derived from chunks; clear them first so the chunk purge
        # does not fail on the foreign key from citation_records.chunk_id.
        await session.execute(delete(CitationRecord).where(CitationRecord.source_document_id == source_document_id))
        await session.execute(delete(DocumentChunk).where(DocumentChunk.source_document_id == source_document_id))
        await session.flush()

    existing_rows = list(
        (
            await session.scalars(
                select(DocumentChunk).where(
                    DocumentChunk.source_document_id.is_(None)
                    if source_document_id is None
                    else DocumentChunk.source_document_id == source_document_id
                )
            )
        ).all()
    )
    existing_by_key = {
        (row.source_document_id, row.chunk_index, row.page_number): row
        for row in existing_rows
    }

    for chunk in chunks:
        checksum = hashlib.sha256(chunk.chunk_text.encode("utf-8")).hexdigest()
        existing = existing_by_key.get((source_document_id, chunk.chunk_index, chunk.page_number))

        is_strong = source_confidence >= 0.8
        if existing is None:
            row = DocumentChunk(
                source_document_id=source_document_id,
                company_symbol=company_symbol,
                source_domain=source_domain,
                doc_year=doc_year,
                doc_type=doc_type,
                language=chunk.language,
                page_number=chunk.page_number,
                chunk_index=chunk.chunk_index,
                token_count=chunk.token_count,
                chunk_text=chunk.chunk_text,
                chunk_checksum=checksum,
                document_checksum=document_checksum,
                document_date=document_date,
                source_confidence=source_confidence,
                is_evidence_strong=is_strong,
                metadata_json=metadata,
            )
            session.add(row)
            rows.append(row)
            existing_by_key[(source_document_id, chunk.chunk_index, chunk.page_number)] = row
            continue

        existing.chunk_text = chunk.chunk_text
        existing.token_count = chunk.token_count
        existing.chunk_checksum = checksum
        existing.source_confidence = source_confidence
        existing.is_evidence_strong = is_strong
        existing.metadata_json = metadata
        rows.append(existing)

    await session.commit()
    return rows


async def upsert_chunk_embedding(
    session: AsyncSession,
    *,
    chunk_id: str,
    embedding_model: str,
    vector: list[float],
) -> DocumentEmbedding:
    row = await session.scalar(
        select(DocumentEmbedding).where(
            DocumentEmbedding.chunk_id == chunk_id,
            DocumentEmbedding.embedding_model == embedding_model,
        )
    )

    if row is None:
        row = DocumentEmbedding(
            chunk_id=chunk_id,
            embedding_model=embedding_model,
            embedding_dim=len(vector),
            embedding_vector=vector,
        )
        session.add(row)
    else:
        row.embedding_dim = len(vector)
        row.embedding_vector = vector

    await session.commit()
    return row


async def upsert_chunk_embeddings(
    session: AsyncSession,
    *,
    embedding_model: str,
    vectors_by_chunk_id: dict[str, list[float]],
) -> int:
    if not vectors_by_chunk_id:
        return 0

    chunk_ids = list(vectors_by_chunk_id)
    existing_rows = list(
        (
            await session.scalars(
                select(DocumentEmbedding).where(
                    DocumentEmbedding.chunk_id.in_(chunk_ids),
                    DocumentEmbedding.embedding_model == embedding_model,
                )
            )
        ).all()
    )
    existing_by_chunk_id = {row.chunk_id: row for row in existing_rows}

    for chunk_id, vector in vectors_by_chunk_id.items():
        row = existing_by_chunk_id.get(chunk_id)
        if row is None:
            session.add(
                DocumentEmbedding(
                    chunk_id=chunk_id,
                    embedding_model=embedding_model,
                    embedding_dim=len(vector),
                    embedding_vector=vector,
                )
            )
            continue

        row.embedding_dim = len(vector)
        row.embedding_vector = vector

    await session.commit()
    return len(vectors_by_chunk_id)


async def list_chunks_for_filters(
    session: AsyncSession,
    *,
    company_symbol: str | None,
    year: int | None,
    doc_type: str | None,
    language: str | None,
    source_domain: str | None,
    limit: int,
) -> list[DocumentChunk]:
    query = select(DocumentChunk)

    if company_symbol:
        query = query.where(DocumentChunk.company_symbol == company_symbol)
    if year is not None:
        query = query.where(DocumentChunk.doc_year == year)
    if doc_type:
        query = query.where(DocumentChunk.doc_type == doc_type)
    if language:
        query = query.where(DocumentChunk.language == language)
    if source_domain:
        query = query.where(DocumentChunk.source_domain == source_domain)

    query = query.order_by(DocumentChunk.document_date.desc().nullslast(), DocumentChunk.created_at.desc()).limit(limit)
    return list((await session.scalars(query)).all())


async def get_embedding_for_chunk(
    session: AsyncSession,
    *,
    chunk_id: str,
    embedding_model: str,
) -> DocumentEmbedding | None:
    return await session.scalar(
        select(DocumentEmbedding).where(
            DocumentEmbedding.chunk_id == chunk_id,
            DocumentEmbedding.embedding_model == embedding_model,
        )
    )


async def list_embeddings_for_chunks(
    session: AsyncSession,
    *,
    chunk_ids: list[str],
    embedding_model: str,
) -> dict[str, list[float]]:
    if not chunk_ids:
        return {}

    vectors_by_chunk_id: dict[str, list[float]] = {}
    unique_chunk_ids = list(dict.fromkeys(chunk_ids))
    batch_size = 16

    for offset in range(0, len(unique_chunk_ids), batch_size):
        batch_ids = unique_chunk_ids[offset : offset + batch_size]
        rows = await session.execute(
            select(DocumentEmbedding.chunk_id, DocumentEmbedding.embedding_vector).where(
                DocumentEmbedding.chunk_id.in_(batch_ids),
                DocumentEmbedding.embedding_model == embedding_model,
            )
        )
        for chunk_id, embedding_vector in rows.all():
            if isinstance(embedding_vector, list):
                vectors_by_chunk_id[chunk_id] = [float(item) for item in embedding_vector]

    return vectors_by_chunk_id


async def record_citation(
    session: AsyncSession,
    *,
    query_text: str,
    company_symbol: str | None,
    chunk_id: str | None,
    source_document_id: str | None,
    score: float,
) -> CitationRecord:
    row = CitationRecord(
        query_text=query_text,
        company_symbol=company_symbol,
        chunk_id=chunk_id,
        source_document_id=source_document_id,
        score=score,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return row
