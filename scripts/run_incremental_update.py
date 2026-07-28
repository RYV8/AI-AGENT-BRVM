#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCUMENT_REFRESH_SCRIPT = ROOT / 'scripts' / 'run_document_refresh.py'
PRICE_BACKFILL_SCRIPT = ROOT / 'scripts' / 'backfill_prices.py'
FINANCIAL_LOAD_SCRIPT = ROOT / 'scripts' / 'load_financial_reference_data.py'
ANALYTICS_SCRIPT = ROOT / 'scripts' / 'build_company_analytics.py'


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Run the full incremental data update pipeline')
    parser.add_argument('--symbols', type=str, default='', help='Optional comma-separated company symbols')
    parser.add_argument('--updated-after', type=str, default='', help='Optional ISO datetime watermark for document refresh')
    parser.add_argument('--lookback-minutes', type=int, default=60, help='Fallback lookback window when updated-after is omitted')
    parser.add_argument('--text-mode', choices=['auto', 'layout', 'none'], default='auto', help='Text extraction mode for documents')
    parser.add_argument('--embedding-backend', choices=['auto', 'hash', 'native'], default='auto', help='Embedding backend for RAG')
    parser.add_argument('--as-of-date', type=str, default='', help='Optional ISO date for analytics rebuild')
    parser.add_argument('--skip-documents', action='store_true', help='Skip document materialization and RAG reindexing')
    parser.add_argument('--skip-prices', action='store_true', help='Skip daily price backfill')
    parser.add_argument('--skip-financials', action='store_true', help='Skip financial/dividend seed reload')
    parser.add_argument('--skip-analytics', action='store_true', help='Skip daily factors and company snapshots rebuild')
    parser.add_argument('--analytics-dry-run', action='store_true', help='Compute analytics without persisting them')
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


def _run_command(command: list[str]) -> dict[str, object]:
    completed = subprocess.run(command, check=False, capture_output=True, text=True)
    output = completed.stdout.strip()
    parsed = _parse_json_output(output)
    if parsed is not None:
        if completed.returncode != 0:
            parsed = {
                **parsed,
                'ok': False,
                'returncode': completed.returncode,
                'stderr': completed.stderr.strip()[-4000:],
            }
        return parsed
    return {
        'ok': completed.returncode == 0,
        'returncode': completed.returncode,
        'stdout': output[-4000:],
        'stderr': completed.stderr.strip()[-4000:],
    }


def _step_ok(summary: dict[str, object]) -> bool:
    if summary.get('ok') is False:
        return False
    if int(summary.get('returncode') or 0) != 0:
        return False
    failed = summary.get('failed')
    return not isinstance(failed, list) or len(failed) == 0


def _symbol_args(symbols: list[str]) -> list[str]:
    return ['--symbols', ','.join(symbols)] if symbols else []


def main() -> dict[str, object]:
    args = parse_args()
    symbols = _parse_symbols(args.symbols)
    cutoff = _parse_cutoff(args.updated_after, lookback_minutes=args.lookback_minutes)

    steps: dict[str, object] = {}
    executed_steps: list[str] = []
    skipped_steps: list[str] = []

    if args.skip_documents:
        skipped_steps.append('documents')
    else:
        executed_steps.append('documents')
        steps['documents'] = _run_command(
            [
                sys.executable,
                str(DOCUMENT_REFRESH_SCRIPT),
                '--updated-after',
                cutoff.isoformat(),
                '--text-mode',
                args.text_mode,
                '--embedding-backend',
                args.embedding_backend,
                *_symbol_args(symbols),
            ]
        )

    if args.skip_prices:
        skipped_steps.append('prices')
    else:
        executed_steps.append('prices')
        steps['prices'] = _run_command(
            [
                sys.executable,
                str(PRICE_BACKFILL_SCRIPT),
                *_symbol_args(symbols),
            ]
        )

    if args.skip_financials:
        skipped_steps.append('financials')
    else:
        executed_steps.append('financials')
        steps['financials'] = _run_command([sys.executable, str(FINANCIAL_LOAD_SCRIPT)])

    if args.skip_analytics:
        skipped_steps.append('analytics')
    else:
        analytics_command = [sys.executable, str(ANALYTICS_SCRIPT), *_symbol_args(symbols)]
        if args.as_of_date.strip():
            analytics_command.extend(['--as-of-date', args.as_of_date.strip()])
        if args.analytics_dry_run:
            analytics_command.append('--dry-run')
        executed_steps.append('analytics')
        steps['analytics'] = _run_command(analytics_command)

    summary = {
        'ok': all(_step_ok(step) for step in steps.values()),
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'updated_after': cutoff.isoformat(),
        'symbols': symbols,
        'executed_steps': executed_steps,
        'skipped_steps': skipped_steps,
        'steps': steps,
    }
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return summary


if __name__ == '__main__':
    result = main()
    raise SystemExit(0 if result.get('ok') else 1)
