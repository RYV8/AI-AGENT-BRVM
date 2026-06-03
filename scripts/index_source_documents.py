#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from sqlalchemy import func, or_, select

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / 'backend'
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.db.models import DocumentChunk, SourceDocument
from app.ingestion.local_paths import resolve_local_path
from app.ingestion.pdf_text import extract_pdf_text, is_sparse_text
from app.db.session import get_session_factory
from app.core.config import get_settings
from app.knowledge.service import KnowledgeService
from app.knowledge.types import DocumentIngestRequest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Index materialized source documents into document_chunks and document_embeddings')
    parser.add_argument('--symbols', type=str, default='', help='Optional comma-separated company symbols')
    parser.add_argument('--document-ids-file', type=str, default='', help='Optional JSON file containing source document ids to reindex')
    parser.add_argument('--limit', type=int, default=0, help='Optional document limit after filtering')
    parser.add_argument('--force', action='store_true', help='Reindex documents even if chunks already exist')
    parser.add_argument('--include-existing', action='store_true', help='Recheck rows even when chunks already exist')
    parser.add_argument('--only-missing-chunks', action='store_true', help='Index only materialized documents that do not yet have chunks')
    parser.add_argument(
        '--text-mode',
        choices=['auto', 'layout', 'none'],
        default='auto',
        help='Text extraction mode: auto may OCR blank PDFs, layout only uses pdftotext, none skips OCR and sidecar generation',
    )
    parser.add_argument('--dry-run', action='store_true', help='Inspect indexable files without writing chunks/embeddings')
    parser.add_argument('--updated-after', type=str, default='', help='Optional ISO datetime watermark for incremental reindexing')
    parser.add_argument('--embedding-backend', choices=['auto', 'hash', 'native'], default='hash', help='Embedding backend to use when generating document vectors')
    return parser.parse_args()


def _parse_symbols(raw_value: str) -> list[str]:
    return [item.strip().upper() for item in raw_value.split(',') if item.strip()]


def _load_document_ids(raw_value: str) -> list[str]:
    value = raw_value.strip()
    if not value:
        return []

    path = Path(value)
    if path.exists() and path.is_file():
        raw_text = path.read_text(encoding='utf-8', errors='replace').strip()
        if not raw_text:
            return []
        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError:
            payload = [line.strip() for line in raw_text.splitlines() if line.strip()]
        if isinstance(payload, list):
            return [str(item).strip() for item in payload if str(item).strip()]
        return [str(payload).strip()] if str(payload).strip() else []

    return [item.strip() for item in value.split(',') if item.strip()]


def _parse_updated_after(raw_value: str) -> datetime | None:
    value = raw_value.strip()
    if not value:
        return None
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _resolve_text_path(file_path: Path) -> Path | None:
    if file_path.suffix.lower() == '.txt':
        try:
            if file_path.read_text(encoding='utf-8', errors='replace').strip():
                return file_path
        except Exception:
            return None
        return None

    def _has_content(candidate: Path) -> bool:
        try:
            text = candidate.read_text(encoding='utf-8', errors='replace').strip()
            return bool(text) and not is_sparse_text(text)
        except Exception:
            return False

    sibling_candidates = [
        file_path.with_name(file_path.stem + '_layout.txt'),
        file_path.with_name(file_path.stem + '_ocr.txt'),
        file_path.with_name(file_path.stem + '.txt'),
        file_path.with_name(file_path.stem + '.layout.txt'),
    ]
    for candidate in sibling_candidates:
        if candidate.exists() and candidate.is_file() and _has_content(candidate):
            return candidate

    return None


def _write_text_sidecar(file_path: Path, page_texts: list[str], suffix: str) -> Path | None:
    normalized = '\f'.join(page_texts).strip()
    if not normalized:
        return None

    sidecar_path = file_path.with_name(file_path.stem + suffix)
    if sidecar_path.exists():
        try:
            if sidecar_path.read_text(encoding='utf-8', errors='replace').strip():
                return sidecar_path
        except Exception:
            pass

    sidecar_path.write_text('\f'.join(page_texts), encoding='utf-8')
    return sidecar_path


def _load_text_payload(file_path: Path, *, text_mode: str) -> tuple[str, list[str]]:
    text_path = _resolve_text_path(file_path)
    if text_path is not None:
        raw_text = text_path.read_text(encoding='utf-8', errors='replace')
    elif file_path.suffix.lower() == '.pdf':
        extraction = extract_pdf_text(file_path, use_ocr_fallback=(text_mode == 'auto'))
        raw_text = extraction.normalized_text
        if text_mode != 'none' and extraction.used_ocr:
            _write_text_sidecar(file_path, extraction.page_texts, '_ocr.txt')
        elif text_mode != 'none' and raw_text.strip():
            _write_text_sidecar(file_path, extraction.page_texts, '_layout.txt')
        return raw_text, extraction.page_texts
    else:
        raw_text = file_path.read_text(encoding='utf-8', errors='replace')

    page_texts = [page.strip() for page in raw_text.split('\f')]
    normalized = '\n\n'.join(page for page in page_texts if page.strip()).strip()
    return normalized, page_texts


async def main() -> dict[str, object]:
    args = parse_args()
    symbols = _parse_symbols(args.symbols)
    document_ids = _load_document_ids(args.document_ids_file)

    session_factory = get_session_factory()
    settings = get_settings()
    knowledge_service = KnowledgeService(settings=settings, embedding_backend=args.embedding_backend)
    updated_after = _parse_updated_after(args.updated_after)

    async with session_factory() as session:
        query = select(SourceDocument)
        if document_ids:
            query = query.where(SourceDocument.id.in_(document_ids))
        if updated_after is not None:
            query = query.where(
                or_(
                    SourceDocument.file_path.is_(None),
                    SourceDocument.last_checked_at >= updated_after,
                )
            )
        elif not args.include_existing:
            if not document_ids:
                query = query.where(SourceDocument.file_path.is_(None))
        if args.only_missing_chunks and not args.force and updated_after is None:
            query = query.outerjoin(DocumentChunk, DocumentChunk.source_document_id == SourceDocument.id).where(
                DocumentChunk.id.is_(None)
            )
        if symbols:
            query = query.where(SourceDocument.company_symbol.in_(symbols))
        query = query.order_by(
            SourceDocument.document_date.desc().nullslast(),
            SourceDocument.first_seen_at.asc(),
        )
        documents = list((await session.scalars(query)).all())
        if args.limit > 0:
            documents = documents[: args.limit]

        force_reindex = args.force or args.include_existing or updated_after is not None or bool(document_ids)

        indexed = 0
        skipped_existing = 0
        skipped_empty = 0
        failed: list[dict[str, object]] = []
        preview: list[dict[str, object]] = []

        for document in documents:
            try:
                existing_chunks = int(
                    await session.scalar(
                        select(func.count()).select_from(DocumentChunk).where(DocumentChunk.source_document_id == document.id)
                    ) or 0
                )
                if existing_chunks > 0 and not force_reindex:
                    skipped_existing += 1
                    continue

                file_path = resolve_local_path(document.file_path, root=ROOT)
                if file_path is None:
                    raise RuntimeError('materialized_file_not_found')

                text_content, page_texts = _load_text_payload(file_path, text_mode=args.text_mode)
                if not text_content.strip():
                    skipped_empty += 1
                    continue

                checksum = document.file_sha256 or hashlib.sha256(text_content.encode('utf-8')).hexdigest()
                payload = DocumentIngestRequest(
                    source_document_id=document.id,
                    company_symbol=document.company_symbol,
                    source_domain=urlparse(document.document_url).netloc or 'local',
                    doc_type=document.document_type,
                    document_date=document.document_date,
                    document_checksum=checksum,
                    source_confidence=document.source_confidence,
                    text_content=text_content,
                    page_texts=page_texts or None,
                    metadata={
                        'title': document.title,
                        'document_url': document.document_url,
                        'file_path': str(file_path),
                    },
                )

                if args.dry_run:
                    result = {
                        'chunks': 'dry_run',
                        'embeddings': 'dry_run',
                        'pages': len(page_texts),
                    }
                else:
                    result = await knowledge_service.ingest_document(
                        session,
                        payload,
                        replace_existing_chunks=force_reindex,
                    )
                    indexed += 1

                preview.append(
                    {
                        'document_id': document.id,
                        'symbol': document.company_symbol,
                        'title': document.title,
                        'pages': len(page_texts),
                        'result': result,
                    }
                )
            except Exception as exc:  # noqa: BLE001
                failed.append(
                    {
                        'document_id': document.id,
                        'symbol': document.company_symbol,
                        'title': document.title,
                        'error': str(exc),
                    }
                )

    summary = {
        'documents_seen': len(documents),
        'indexed': indexed,
        'skipped_existing': skipped_existing,
        'skipped_empty': skipped_empty,
        'failed': failed,
        'preview': preview,
    }
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return summary


if __name__ == '__main__':
    asyncio.run(main())
