#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MATERIALIZE_SCRIPT = ROOT / 'scripts' / 'materialize_source_documents.py'
INDEX_SCRIPT = ROOT / 'scripts' / 'index_source_documents.py'


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Run incremental document refresh and reindexing')
    parser.add_argument('--symbols', type=str, default='', help='Optional comma-separated company symbols')
    parser.add_argument('--updated-after', type=str, default='', help='Optional ISO datetime watermark')
    parser.add_argument('--lookback-minutes', type=int, default=60, help='Fallback lookback window when updated-after is omitted')
    parser.add_argument('--text-mode', choices=['auto', 'layout', 'none'], default='auto', help='Text extraction mode for materialization')
    parser.add_argument('--embedding-backend', choices=['auto', 'hash', 'native'], default='auto', help='Embedding backend used during reindex')
    return parser.parse_args()


def _parse_symbols(raw_value: str) -> list[str]:
    return [item.strip().upper() for item in raw_value.split(',') if item.strip()]


def _parse_cutoff(raw_value: str, *, lookback_minutes: int) -> datetime:
    if raw_value.strip():
        parsed = datetime.fromisoformat(raw_value.strip())
    else:
        parsed = datetime.now(timezone.utc) - timedelta(minutes=max(1, lookback_minutes))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _run_command(command: list[str]) -> dict[str, object]:
    completed = subprocess.run(command, check=True, capture_output=True, text=True)
    output = completed.stdout.strip()
    if not output:
        return {'stdout': '', 'stderr': completed.stderr.strip()}
    parsed = _parse_json_output(output)
    if parsed is not None:
        return parsed
    return {'stdout': output, 'stderr': completed.stderr.strip()}


def _parse_json_output(output: str) -> dict[str, object] | None:
    stripped = output.strip()
    if not stripped:
        return None
    try:
        parsed = json.loads(stripped)
    except json.JSONDecodeError:
        parsed = None
    if isinstance(parsed, dict):
        return parsed

    lines = stripped.splitlines()
    for idx in range(len(lines) - 1, -1, -1):
        if not lines[idx].lstrip().startswith('{'):
            continue
        candidate = '\n'.join(lines[idx:])
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            return parsed
    return None


def main() -> dict[str, object]:
    args = parse_args()
    symbols = _parse_symbols(args.symbols)
    cutoff = _parse_cutoff(args.updated_after, lookback_minutes=args.lookback_minutes)

    common_symbol_args = ['--symbols', ','.join(symbols)] if symbols else []
    materialize_command = [
        sys.executable,
        str(MATERIALIZE_SCRIPT),
        '--include-existing',
        '--refresh-existing',
        '--updated-after',
        cutoff.isoformat(),
        '--text-mode',
        args.text_mode,
        *common_symbol_args,
    ]
    index_command = [
        sys.executable,
        str(INDEX_SCRIPT),
        '--include-existing',
        '--text-mode',
        args.text_mode,
        '--embedding-backend',
        args.embedding_backend,
        *common_symbol_args,
    ]

    materialize_summary = _run_command(materialize_command)
    changed_document_ids = materialize_summary.get('changed_document_ids', [])
    document_ids_path: str | None = None
    if isinstance(changed_document_ids, list) and changed_document_ids:
        with tempfile.NamedTemporaryFile('w', delete=False, suffix='.json') as handle:
            json.dump(changed_document_ids, handle, ensure_ascii=True)
            document_ids_path = handle.name
        try:
            index_summary = _run_command([
                *index_command,
                '--document-ids-file',
                document_ids_path,
            ])
        finally:
            try:
                os.unlink(document_ids_path)
            except FileNotFoundError:
                pass
    else:
        index_summary = {
            'stdout': '',
            'stderr': 'no_changed_documents_to_index',
            'documents_seen': 0,
            'indexed': 0,
            'skipped_existing': 0,
            'skipped_empty': 0,
            'failed': [],
            'preview': [],
        }

    summary = {
        'updated_after': cutoff.isoformat(),
        'symbols': symbols,
        'materialize': materialize_summary,
        'index': index_summary,
    }
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return summary


if __name__ == '__main__':
    main()
