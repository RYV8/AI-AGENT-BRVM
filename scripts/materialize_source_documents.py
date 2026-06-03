#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import mimetypes
import re
import subprocess
import sys
import unicodedata
from functools import lru_cache
from difflib import SequenceMatcher
from datetime import date, datetime, timezone
from html import unescape
from pathlib import Path
from urllib.parse import urljoin, urlparse, urlunparse

from sqlalchemy import or_, select

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / 'backend'
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.db.models import SourceDocument
from app.ingestion.pdf_text import extract_pdf_text, is_sparse_text
from app.ingestion.local_paths import REPO_PREFIX, resolve_local_path
from app.db.session import get_session_factory

OFFICIAL_SEED_ROOT = ROOT / 'storage' / 'raw' / 'normalized' / 'official_seed'
MATERIALIZED_ROOT = ROOT / 'storage' / 'raw' / 'normalized' / 'source_documents'
YEAR_PATTERN = re.compile(r'(?:19|20)\d{2}')
FLOWPAPER_VIEWER_PATTERN = re.compile(r'<div id=\"documentViewer\"[^>]*>(.*?)</div>', re.IGNORECASE | re.DOTALL)
FLOWPAPER_PAGE_PATTERN = re.compile(r'index\.php\?page=(\d+)')
FLOWPAPER_JSONFILE_PATTERN = re.compile(r"JSONFile\s*:\s*'([^']+)'", re.IGNORECASE)
INSECURE_SSL_HOSTS = {'www.cie.ci', 'www.onatel.bf', 'nsiabanque.ci', 'www.nsiabanque.ci', 'boaniger.com', 'www.boaniger.com'}
FLOWPAPER_HOSTS = {'www.cie.ci', 'www.sodeci.ci'}
DOCUMENT_URL_CANONICAL_HOSTS = {'nsiabanque.ci': 'www.nsiabanque.ci'}
UUID_SUFFIX_PATTERN = re.compile(r'-(?:[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})$', re.IGNORECASE)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Materialize source_documents to local storage and backfill file metadata')
    parser.add_argument('--symbols', type=str, default='', help='Optional comma-separated company symbols')
    parser.add_argument('--document-ids-file', type=str, default='', help='Optional JSON file containing source document ids to materialize')
    parser.add_argument('--limit', type=int, default=0, help='Optional row limit after filtering')
    parser.add_argument('--latest-first', action='store_true', help='Prioritize most recent documents when selecting rows')
    parser.add_argument('--include-existing', action='store_true', help='Recheck rows even when file_path is already set')
    parser.add_argument('--refresh-existing', action='store_true', help='Force re-download of already materialized documents')
    parser.add_argument('--updated-after', type=str, default='', help='Optional ISO datetime watermark for incremental refreshes')
    parser.add_argument(
        '--only-stale-file-paths',
        action='store_true',
        help='Restrict processing to documents with NULL file_path or legacy /repo/ paths',
    )
    parser.add_argument('--download-timeout', type=int, default=900, help='Curl max-time in seconds for remote downloads')
    parser.add_argument('--download-retries', type=int, default=3, help='Curl retry count for remote downloads')
    parser.add_argument('--download-retry-delay', type=int, default=2, help='Curl retry delay in seconds')
    parser.add_argument(
        '--text-mode',
        choices=['auto', 'layout', 'none'],
        default='auto',
        help='Text sidecar mode: auto may OCR blank PDFs, layout only uses pdftotext, none skips sidecar generation',
    )
    parser.add_argument('--dry-run', action='store_true', help='Inspect and prepare without database writes')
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


def _is_legacy_materialization_path(file_path: str | None) -> bool:
    return file_path is not None and str(file_path).startswith(REPO_PREFIX)


def _parse_updated_after(raw_value: str) -> datetime | None:
    value = raw_value.strip()
    if not value:
        return None
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _slugify(value: str, *, max_length: int | None = None) -> str:
    normalized = unicodedata.normalize('NFKD', value)
    ascii_only = ''.join(character for character in normalized if not unicodedata.combining(character))
    ascii_only = ascii_only.lower()
    ascii_only = re.sub(r'[^a-z0-9]+', '-', ascii_only)
    ascii_only = re.sub(r'-+', '-', ascii_only).strip('-') or 'document'
    if max_length is not None and len(ascii_only) > max_length:
        ascii_only = ascii_only[:max_length].rstrip('-') or 'document'
    return ascii_only


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _parse_pdfinfo_date(value: str) -> date | None:
    parts = value.split(':', 1)
    if len(parts) != 2:
        return None
    tokens = parts[1].strip().split()
    if len(tokens) < 4:
        return None

    month_lookup = {
        'Jan': 1,
        'Feb': 2,
        'Mar': 3,
        'Apr': 4,
        'May': 5,
        'Jun': 6,
        'Jul': 7,
        'Aug': 8,
        'Sep': 9,
        'Oct': 10,
        'Nov': 11,
        'Dec': 12,
    }
    month = month_lookup.get(tokens[1])
    if month is None:
        return None

    year_index = 4 if len(tokens) >= 5 and ':' in tokens[3] else 3
    try:
        return date(int(tokens[year_index]), month, int(tokens[2]))
    except ValueError:
        return None


def _pdf_metadata_date(path: Path) -> date | None:
    try:
        output = subprocess.run(['pdfinfo', str(path)], check=True, capture_output=True, text=True).stdout
    except Exception:
        return None
    for prefix in ('CreationDate:', 'ModDate:'):
        for line in output.splitlines():
            if line.startswith(prefix):
                parsed = _parse_pdfinfo_date(line)
                if parsed is not None:
                    return parsed
    return None


def _infer_document_date(*values: str | None) -> date | None:
    joined = ' '.join(value for value in values if value)
    for pattern, fmt in (
        (r'(?P<date>\d{2}/\d{2}/\d{4})', '%d/%m/%Y'),
        (r'(?P<date>\d{2}-\d{2}-\d{4})', '%d-%m-%Y'),
        (r'(?P<date>\d{4}-\d{2}-\d{2})', '%Y-%m-%d'),
    ):
        match = re.search(pattern, joined)
        if match:
            try:
                return datetime.strptime(match.group('date'), fmt).date()
            except ValueError:
                continue
    return None


def _scan_official_seed_index() -> dict[str, dict[str, str | None]]:
    mapping: dict[str, dict[str, str | None]] = {}
    if not OFFICIAL_SEED_ROOT.exists():
        return mapping

    for bundle_dir in sorted(OFFICIAL_SEED_ROOT.iterdir()):
        if not bundle_dir.is_dir():
            continue
        pdf_candidates = sorted(bundle_dir.glob('*.pdf'))
        text_candidates = sorted(path for path in bundle_dir.glob('*.txt') if path.is_file())
        pdf_path = str(pdf_candidates[0]) if pdf_candidates else None
        text_path = str(text_candidates[0]) if text_candidates else None

        for jsonl_path in sorted(bundle_dir.glob('*.jsonl')):
            for raw_line in jsonl_path.read_text(encoding='utf-8').splitlines():
                if not raw_line.strip():
                    continue
                row = json.loads(raw_line)
                source_document_url = row.get('source_document_url')
                if not source_document_url:
                    continue
                artifact = {
                    'pdf_path': pdf_path,
                    'text_path': text_path,
                    'document_date': row.get('source_document_date') or row.get('publication_date'),
                }
                for candidate_url in _document_url_candidates(str(source_document_url)):
                    mapping[candidate_url] = artifact
    return mapping

def _artifact_slug(path: Path) -> str:
    stem = path.stem
    if stem.endswith('_layout'):
        stem = stem.removesuffix('_layout')
    elif stem.endswith('_ocr'):
        stem = stem.removesuffix('_ocr')
    stem = UUID_SUFFIX_PATTERN.sub('', stem)
    return _slugify(stem)


def _looks_like_file_url(value: str | None) -> bool:
    if not value:
        return False
    suffix = Path(urlparse(value).path).suffix.lower()
    return suffix in {'.pdf', '.txt', '.html', '.htm', '.xml'}


@lru_cache(maxsize=1)
def _artifact_candidates() -> tuple[Path, ...]:
    candidates: list[Path] = []
    for search_root in (MATERIALIZED_ROOT, OFFICIAL_SEED_ROOT):
        if not search_root.exists():
            continue
        for path in search_root.rglob('*'):
            if path.is_file() and path.suffix.lower() in {'.pdf', '.txt'}:
                candidates.append(path)
    return tuple(sorted(candidates))


def _candidate_matches_company_symbol(path: Path, company_symbol: str) -> bool:
    symbol = company_symbol.strip().lower()
    if not symbol:
        return False
    return any(symbol in _slugify(part) for part in path.parts)


def _resolve_existing_materialized_artifact(*, document: dict[str, object]) -> Path | None:
    document_url = str(document.get('document_url') or '')
    discovered_from_url = str(document.get('discovered_from_url') or '')
    title = str(document.get('title') or '')
    company_symbol = str(document.get('company_symbol') or '')

    if not any(_looks_like_file_url(value) for value in (document_url, discovered_from_url)):
        return None

    document_date = document.get('document_date')
    candidate_year = None
    if isinstance(document_date, date):
        candidate_year = str(document_date.year)
    else:
        for raw_value in (title, document_url, discovered_from_url):
            if not raw_value:
                continue
            match = YEAR_PATTERN.search(raw_value)
            if match is not None:
                candidate_year = match.group(0)
                break

    source_slugs: list[str] = []
    for raw_value in (title, document_url, discovered_from_url):
        if not raw_value:
            continue
        parsed = urlparse(raw_value)
        normalized_value = ' '.join(value for value in (parsed.path, parsed.query, parsed.fragment) if value)
        source_slugs.append(_slugify(normalized_value or raw_value))
    source_slugs = [value for value in source_slugs if value]

    candidates = list(_artifact_candidates())
    exact_symbol_candidates = [candidate for candidate in candidates if _candidate_matches_company_symbol(candidate, company_symbol)]
    if exact_symbol_candidates:
        candidates = exact_symbol_candidates

    best_path: Path | None = None
    best_score = 0
    for candidate in candidates:
        candidate_slug = _artifact_slug(candidate)
        if not candidate_slug:
            continue

        ratio = 0.0
        for source_slug in source_slugs:
            ratio = max(ratio, SequenceMatcher(None, source_slug, candidate_slug).ratio())

        if ratio < 0.75:
            continue

        candidate_score = int(ratio * 100)
        candidate_parts = {part.lower() for part in candidate.parts}
        candidate_path = candidate.as_posix().lower()
        if company_symbol and company_symbol.lower() in candidate_parts:
            candidate_score += 15
        if candidate_year and candidate_year in candidate_parts:
            candidate_score += 10
        if company_symbol and f'/{company_symbol.lower()}/' in candidate_path:
            candidate_score += 8
        if candidate.suffix.lower() == '.pdf':
            candidate_score += 4
        else:
            candidate_score += 2

        if candidate_score > best_score or (candidate_score == best_score and best_path is not None and str(candidate) < str(best_path)):
            best_score = candidate_score
            best_path = candidate

    score_threshold = 60 if exact_symbol_candidates else 85
    if best_path is None or best_score < score_threshold:
        return None
    return best_path


def _guess_extension(document_url: str, mime_type: str | None) -> str:
    parsed = urlparse(document_url)
    suffix = Path(parsed.path).suffix.lower()
    if suffix in {'.pdf', '.txt', '.html'}:
        return suffix
    if mime_type:
        guessed = mimetypes.guess_extension(mime_type, strict=False)
        if guessed:
            return guessed
    return '.pdf'


def _https_fallback_url(document_url: str) -> str | None:
    parsed = urlparse(document_url)
    if parsed.scheme.lower() != 'http' or not parsed.netloc:
        return None
    return urlunparse(('https', parsed.netloc, parsed.path, parsed.params, parsed.query, parsed.fragment))


def _document_url_candidates(document_url: str) -> list[str]:
    parsed = urlparse(document_url)
    candidates: list[str] = []

    def add(candidate: str | None) -> None:
        if candidate and candidate not in candidates:
            candidates.append(candidate)

    add(document_url)
    add(_https_fallback_url(document_url))

    alias_host = DOCUMENT_URL_CANONICAL_HOSTS.get(parsed.netloc.lower())
    if alias_host:
        scheme = 'https' if parsed.scheme.lower() != 'https' else parsed.scheme
        add(urlunparse((scheme, alias_host, parsed.path, parsed.params, parsed.query, parsed.fragment)))

    return candidates


def _build_curl_command(
    *,
    document_url: str,
    target_path: Path,
    timeout_seconds: int,
    retry_count: int,
    retry_delay_seconds: int,
    connect_timeout_seconds: int = 30,
    insecure: bool = False,
) -> list[str]:
    command = [
        'curl',
        '-L',
        '--fail',
        '--silent',
        '--show-error',
        '--retry',
        str(max(0, retry_count)),
        '--retry-all-errors',
        '--retry-delay',
        str(max(0, retry_delay_seconds)),
        '--connect-timeout',
        str(max(0, connect_timeout_seconds)),
        '--connect-timeout',
        str(max(0, connect_timeout_seconds)),
        '--max-time',
        str(timeout_seconds),
        '-C',
        '-',
        '-g',
    ]
    if insecure:
        command.append('-k')
    command.extend(['-o', str(target_path), document_url])
    return command


def _fetch_url_text(*, document_url: str, timeout_seconds: int, retry_count: int = 3, retry_delay_seconds: int = 2, connect_timeout_seconds: int = 30, allow_not_found: bool = False) -> str:
    candidates = _document_url_candidates(document_url)
    last_error: subprocess.CalledProcessError | None = None

    for index, candidate_url in enumerate(candidates):
        command = [
            'curl',
            '-L',
            '--fail',
            '--silent',
            '--show-error',
            '--retry',
            str(max(0, retry_count)),
            '--retry-all-errors',
            '--retry-delay',
            str(max(0, retry_delay_seconds)),
            '--connect-timeout',
            str(max(0, connect_timeout_seconds)),
            '--connect-timeout',
            str(max(0, connect_timeout_seconds)),
            '--max-time',
            str(timeout_seconds),
            '-g',
            candidate_url,
        ]
        hostname = urlparse(candidate_url).netloc.lower()
        is_flowpaper_page = hostname in FLOWPAPER_HOSTS and 'index.php?page=' in candidate_url
        allow_empty = allow_not_found or is_flowpaper_page
        try:
            return subprocess.run(command, check=True, capture_output=True, text=True).stdout
        except subprocess.CalledProcessError as exc:
            last_error = exc
            if exc.returncode == 60 and hostname in INSECURE_SSL_HOSTS:
                insecure_command = command.copy()
                insecure_command.insert(1, '-k')
                try:
                    return subprocess.run(insecure_command, check=True, capture_output=True, text=True).stdout
                except subprocess.CalledProcessError as insecure_exc:
                    last_error = insecure_exc
                    if insecure_exc.returncode == 22 and allow_empty and index == len(candidates) - 1:
                        return ''
            if exc.returncode == 22 and allow_empty and index == len(candidates) - 1:
                return ''
            if index == len(candidates) - 1 and last_error is not None:
                raise last_error

    raise RuntimeError('unreachable')


def _flowpaper_prefix_path(document_url: str) -> str | None:
    parsed = urlparse(document_url)
    if parsed.netloc.lower() not in FLOWPAPER_HOSTS or '/docs/' not in parsed.path:
        return None
    prefix, separator, _ = parsed.path.partition('/docs/')
    if not separator:
        return None
    return prefix.rstrip('/')


def _flowpaper_root_url(document_url: str) -> str | None:
    parsed = urlparse(document_url)
    prefix_path = _flowpaper_prefix_path(document_url)
    if prefix_path is None:
        return None
    return urlunparse((parsed.scheme or 'https', parsed.netloc, prefix_path + '/', '', '', ''))


def _flowpaper_viewer_url(document_url: str) -> str | None:
    parsed = urlparse(document_url)
    prefix_path = _flowpaper_prefix_path(document_url)
    if prefix_path is None:
        return None
    viewer_path = prefix_path + '/index.php?page=1'
    return urlunparse((parsed.scheme or 'https', parsed.netloc, viewer_path, '', '', ''))


def _extract_flowpaper_page(*, viewer_url: str, page_number: int, timeout_seconds: int, retry_count: int, retry_delay_seconds: int) -> tuple[str, int | None]:
    page_url = viewer_url.replace('page=1', f'page={page_number}')
    html = _fetch_url_text(document_url=page_url, timeout_seconds=timeout_seconds, retry_count=retry_count, retry_delay_seconds=retry_delay_seconds)

    match = FLOWPAPER_VIEWER_PATTERN.search(html)
    if match is None:
        return '', None

    fragment = match.group(1)
    next_pages = sorted({int(value) for value in FLOWPAPER_PAGE_PATTERN.findall(fragment) if int(value) > page_number})
    cleaned = re.sub(r'<a [^>]*>.*?</a>', ' ', fragment, flags=re.IGNORECASE | re.DOTALL)
    cleaned = re.sub(r'<br\s*/?>', '\n', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'<[^>]+>', ' ', cleaned)
    cleaned = unescape(cleaned)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned, (next_pages[0] if next_pages else None)


def _extract_flowpaper_json_pages(*, document_url: str, timeout_seconds: int, retry_count: int, retry_delay_seconds: int) -> list[str]:
    root_url = _flowpaper_root_url(document_url)
    if root_url is None:
        return []

    html = _fetch_url_text(document_url=root_url, timeout_seconds=timeout_seconds, retry_count=retry_count, retry_delay_seconds=retry_delay_seconds)
    match = FLOWPAPER_JSONFILE_PATTERN.search(html)
    if match is None:
        return []

    json_pattern = match.group(1)
    for page_candidate in (10, 3, 2, 1, 5):
        json_url = urljoin(root_url, json_pattern.replace('{page}', str(page_candidate)))
        raw_payload = _fetch_url_text(
            document_url=json_url,
            timeout_seconds=timeout_seconds,
            retry_count=retry_count,
            retry_delay_seconds=retry_delay_seconds,
            allow_not_found=True,
        )
        if not raw_payload.strip():
            continue
        try:
            payload = json.loads(raw_payload)
        except json.JSONDecodeError:
            continue
        if not isinstance(payload, list):
            continue

        pages: list[str] = []
        for page in payload:
            text_entries = page.get('text') if isinstance(page, dict) else None
            if not isinstance(text_entries, list):
                continue
            fragments = [
                str(entry[5]).strip()
                for entry in text_entries
                if isinstance(entry, list) and len(entry) >= 6 and str(entry[5]).strip()
            ]
            if not fragments:
                continue
            page_text = re.sub(r'\s+', ' ', ' '.join(fragments)).strip()
            if page_text:
                pages.append(page_text)
        if pages:
            return pages

    return []


def _materialize_flowpaper_text(*, document_url: str, target_path: Path, timeout_seconds: int, retry_count: int, retry_delay_seconds: int) -> Path | None:
    viewer_url = _flowpaper_viewer_url(document_url)
    if viewer_url is None:
        return None

    target_path.parent.mkdir(parents=True, exist_ok=True)
    partial_path = target_path.with_suffix(target_path.suffix + '.part')
    if target_path.exists() and target_path.stat().st_size > 0:
        return target_path

    pages: list[str] = []
    current_page = 1
    seen_pages: set[int] = set()
    while current_page not in seen_pages and current_page <= 600:
        seen_pages.add(current_page)
        page_text, next_page = _extract_flowpaper_page(
            viewer_url=viewer_url,
            page_number=current_page,
            timeout_seconds=timeout_seconds,
            retry_count=retry_count,
            retry_delay_seconds=retry_delay_seconds,
        )
        if page_text:
            pages.append(page_text)
        if next_page is None:
            break
        current_page = next_page

    if not pages:
        pages = _extract_flowpaper_json_pages(document_url=document_url, timeout_seconds=timeout_seconds, retry_count=retry_count, retry_delay_seconds=retry_delay_seconds)
    if not pages:
        raise RuntimeError('flowpaper_text_not_found')

    partial_path.write_text('\f'.join(pages), encoding='utf-8')
    partial_path.replace(target_path)
    return target_path


def _download_document(*, document_url: str, target_path: Path, timeout_seconds: int, retry_count: int, retry_delay_seconds: int) -> Path:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    partial_path = target_path.with_suffix(target_path.suffix + '.part')

    if target_path.exists() and target_path.stat().st_size > 0:
        return target_path

    candidates = _document_url_candidates(document_url)
    last_error: subprocess.CalledProcessError | None = None
    for index, candidate_url in enumerate(candidates):
        command = _build_curl_command(document_url=candidate_url, target_path=partial_path, timeout_seconds=timeout_seconds, retry_count=retry_count, retry_delay_seconds=retry_delay_seconds)
        try:
            subprocess.run(command, check=True)
            partial_path.replace(target_path)
            return target_path
        except subprocess.CalledProcessError as exc:
            last_error = exc
            hostname = urlparse(candidate_url).netloc.lower()
            if exc.returncode == 60 and hostname in INSECURE_SSL_HOSTS:
                insecure_command = _build_curl_command(
                    document_url=candidate_url,
                    target_path=partial_path,
                    timeout_seconds=timeout_seconds,
                    retry_count=retry_count,
                    retry_delay_seconds=retry_delay_seconds,
                    insecure=True,
                )
                try:
                    subprocess.run(insecure_command, check=True)
                    partial_path.replace(target_path)
                    return target_path
                except subprocess.CalledProcessError as insecure_exc:
                    last_error = insecure_exc
            if index == len(candidates) - 1 and last_error is not None:
                raise last_error

    raise RuntimeError('download_failed')


def _ensure_text_sidecar(path: Path, *, mode: str) -> tuple[Path | None, bool]:
    if path.suffix.lower() != '.pdf':
        return None, False

    layout_path = path.with_name(path.stem + '_layout.txt')
    ocr_path = path.with_name(path.stem + '_ocr.txt')
    if layout_path.exists():
        layout_text = layout_path.read_text(encoding='utf-8', errors='replace').strip()
        if layout_text and not is_sparse_text(layout_text):
            return layout_path, False
    if ocr_path.exists() and ocr_path.read_text(encoding='utf-8', errors='replace').strip():
        return ocr_path, False

    if mode == 'none':
        return None, False

    extraction = extract_pdf_text(path, use_ocr_fallback=(mode == 'auto'))
    if not extraction.normalized_text:
        return None, False

    target_path = ocr_path if extraction.used_ocr else layout_path
    target_path.write_text('\f'.join(extraction.page_texts), encoding='utf-8')
    return (target_path if target_path.exists() else None, True)


def _candidate_year(*, document_date: date | None, title: str | None, document_url: str | None, discovered_from_url: str | None) -> str:
    if document_date is not None:
        return str(document_date.year)
    for value in (title, document_url, discovered_from_url):
        if not value:
            continue
        match = YEAR_PATTERN.search(value)
        if match:
            return match.group(0)
    return 'undated'


def _source_domain_slug(*, document_url: str | None, discovered_from_url: str | None) -> str:
    for candidate in (document_url, discovered_from_url):
        if not candidate:
            continue
        netloc = urlparse(candidate).netloc
        if netloc:
            return _slugify(netloc)
    return 'source'


def _fallback_year_end_date(*, document_date: date | None, title: str | None, document_url: str | None, discovered_from_url: str | None) -> date | None:
    candidate_year = _candidate_year(
        document_date=document_date,
        title=title,
        document_url=document_url,
        discovered_from_url=discovered_from_url,
    )
    if candidate_year.isdigit():
        return date(int(candidate_year), 12, 31)
    return None


async def main() -> dict[str, object]:
    args = parse_args()
    symbols = _parse_symbols(args.symbols)
    document_ids = _load_document_ids(args.document_ids_file)
    seed_index = _scan_official_seed_index()

    session_factory = get_session_factory()
    updated_after = _parse_updated_after(args.updated_after)
    async with session_factory() as session:
        if args.latest_first:
            query = select(SourceDocument).order_by(
                SourceDocument.document_date.desc().nullslast(),
                SourceDocument.first_seen_at.desc(),
            )
        else:
            query = select(SourceDocument).order_by(SourceDocument.first_seen_at.asc())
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
            query = query.where(SourceDocument.file_path.is_(None))
        if symbols:
            query = query.where(SourceDocument.company_symbol.in_(symbols))
        documents = [
            {
                'id': document.id,
                'company_symbol': document.company_symbol,
                'document_url': document.document_url,
                'discovered_from_url': document.discovered_from_url,
                'file_path': document.file_path,
                'mime_type': document.mime_type,
                'document_date': document.document_date,
                'title': document.title,
            }
            for document in list((await session.scalars(query)).all())
        ]
        if args.only_stale_file_paths:
            documents = [
                document
                for document in documents
                if document['file_path'] is None or _is_legacy_materialization_path(document['file_path'])
            ]
        if args.limit > 0:
            documents = documents[: args.limit]

        summary = {
            'documents_seen': len(documents),
            'materialized': 0,
            'seed_hits': 0,
            'downloaded': 0,
            'updated_existing': 0,
            'changed_document_ids': [],
            'failed': [],
        }

        for document in documents:
            document_id = document['id']
            document_symbol = document['company_symbol']
            document_url = document['document_url']
            try:
                source_path: Path | None = None
                source_mime_type = document['mime_type']
                inferred_date = document['document_date'] or _infer_document_date(
                    document['title'],
                    document['document_url'],
                    document['discovered_from_url'],
                )
                if inferred_date is None:
                    inferred_date = _fallback_year_end_date(
                        document_date=document['document_date'],
                        title=document['title'],
                        document_url=document['document_url'],
                        discovered_from_url=document['discovered_from_url'],
                    )

                seed_artifact = seed_index.get(document['document_url'])
                if seed_artifact and seed_artifact.get('pdf_path'):
                    source_path = Path(str(seed_artifact['pdf_path']))
                    source_mime_type = 'application/pdf'
                    if inferred_date is None and seed_artifact.get('document_date'):
                        inferred_date = date.fromisoformat(str(seed_artifact['document_date']))
                    summary['seed_hits'] += 1
                elif seed_artifact and seed_artifact.get('text_path'):
                    source_path = Path(str(seed_artifact['text_path']))
                    source_mime_type = 'text/plain'
                    if inferred_date is None and seed_artifact.get('document_date'):
                        inferred_date = date.fromisoformat(str(seed_artifact['document_date']))
                    summary['seed_hits'] += 1
                elif document['file_path'] and not args.refresh_existing:
                    candidate = resolve_local_path(document['file_path'], root=ROOT)
                    if candidate is not None:
                        source_path = candidate
                if source_path is None:
                    resolved_local_artifact = _resolve_existing_materialized_artifact(document=document)
                    if resolved_local_artifact is not None:
                        source_path = resolved_local_artifact
                        source_mime_type = 'application/pdf' if source_path.suffix.lower() == '.pdf' else 'text/plain'
                if source_path is None:
                    source_domain = _source_domain_slug(
                        document_url=document['document_url'],
                        discovered_from_url=document['discovered_from_url'],
                    )
                    symbol = _slugify(document['company_symbol'] or 'unassigned')
                    year = _candidate_year(
                        document_date=document['document_date'],
                        title=document['title'],
                        document_url=document['document_url'],
                        discovered_from_url=document['discovered_from_url'],
                    )
                    flowpaper_viewer_url = _flowpaper_viewer_url(document['document_url'])
                    extension = '.txt' if flowpaper_viewer_url is not None else _guess_extension(document['document_url'], document['mime_type'])
                    title_slug = _slugify(document['title'], max_length=120)
                    target_path = MATERIALIZED_ROOT / source_domain / symbol / year / f'{title_slug}-{document_id}{extension}'
                    if flowpaper_viewer_url is not None:
                        source_path = _materialize_flowpaper_text(
                            document_url=document['document_url'],
                            target_path=target_path,
                            timeout_seconds=args.download_timeout,
                            retry_count=args.download_retries,
                            retry_delay_seconds=args.download_retry_delay,
                        )
                        source_mime_type = 'text/plain'
                    else:
                        source_path = _download_document(
                            document_url=document['document_url'],
                            target_path=target_path,
                            timeout_seconds=args.download_timeout,
                            retry_count=args.download_retries,
                            retry_delay_seconds=args.download_retry_delay,
                        )
                        if source_mime_type is None and source_path.suffix.lower() == '.pdf':
                            source_mime_type = 'application/pdf'
                    summary['downloaded'] += 1

                if source_path is None or not source_path.exists():
                    raise RuntimeError('materialized_file_missing')

                if source_mime_type is None:
                    source_mime_type = mimetypes.guess_type(source_path.name)[0] or 'application/octet-stream'
                if inferred_date is None and source_path.suffix.lower() == '.pdf':
                    inferred_date = _pdf_metadata_date(source_path)

                _sidecar_path, sidecar_changed = _ensure_text_sidecar(source_path, mode=args.text_mode)
                file_sha256 = _sha256_file(source_path)

                if args.dry_run:
                    summary['materialized'] += 1
                    continue

                document_record = await session.get(SourceDocument, document_id)
                if document_record is None:
                    raise RuntimeError('materialized_document_missing')

                changed = False
                if document_record.file_path != str(source_path):
                    document_record.file_path = str(source_path)
                    changed = True
                if document_record.file_sha256 != file_sha256:
                    document_record.file_sha256 = file_sha256
                    changed = True
                if document_record.mime_type != source_mime_type:
                    document_record.mime_type = source_mime_type
                    changed = True
                if document_record.document_date is None and inferred_date is not None:
                    document_record.document_date = inferred_date
                    changed = True
                if document_record.status != 'materialized':
                    document_record.status = 'materialized'
                    changed = True
                document_record.last_checked_at = datetime.now(timezone.utc)

                changed = changed or sidecar_changed

                if changed:
                    summary['materialized'] += 1
                    summary['changed_document_ids'].append(document_id)
                else:
                    summary['updated_existing'] += 1
                await session.commit()
            except Exception as exc:  # noqa: BLE001
                await session.rollback()
                summary['failed'].append(
                    {
                        'document_id': document_id,
                        'symbol': document_symbol,
                        'url': document_url,
                        'error': str(exc),
                    }
                )

    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return summary


if __name__ == '__main__':
    asyncio.run(main())
