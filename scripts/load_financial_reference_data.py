#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / 'backend'
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.db.session import get_session_factory
from app.ingestion.repository import (
    sync_source_registry,
    upsert_dividends,
    upsert_financial_periods,
    upsert_financial_statement_lines,
)
from app.ingestion.types import DividendRecord, FinancialPeriodRecord, FinancialStatementLineRecord

DEFAULT_INPUT_ROOT = ROOT / 'storage' / 'raw' / 'normalized' / 'official_seed'
_JSONL_FILENAMES = (
    'financial_periods.jsonl',
    'financial_statement_lines.jsonl',
    'dividends.jsonl',
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description='Load financial periods, financial statement lines, and dividends from one or more seed JSONL bundles'
    )
    parser.add_argument(
        '--input-dir',
        dest='input_dirs',
        type=Path,
        action='append',
        default=[],
        help='Seed bundle directory. Repeat the flag to load multiple bundles explicitly.',
    )
    parser.add_argument(
        '--input-root',
        type=Path,
        default=DEFAULT_INPUT_ROOT,
        help='Root directory scanned when --input-dir is omitted. Each child directory containing JSONL seed files is loaded.',
    )
    return parser.parse_args()


def _parse_date(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def _read_jsonl(path: Path) -> list[dict[str, object]]:
    if not path.exists():
        return []
    rows: list[dict[str, object]] = []
    for raw_line in path.read_text(encoding='utf-8').splitlines():
        if raw_line.strip():
            rows.append(json.loads(raw_line))
    return rows


def _collect_input_dirs(explicit_dirs: list[Path], input_root: Path) -> list[Path]:
    discovered: list[Path] = []

    if explicit_dirs:
        for item in explicit_dirs:
            candidate = item if item.is_absolute() else (ROOT / item)
            if candidate.is_dir():
                discovered.append(candidate.resolve())
    elif input_root.exists():
        for candidate in sorted(input_root.iterdir()):
            if not candidate.is_dir():
                continue
            if any((candidate / filename).exists() for filename in _JSONL_FILENAMES):
                discovered.append(candidate.resolve())

    deduped: list[Path] = []
    seen: set[str] = set()
    for candidate in discovered:
        key = str(candidate)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(candidate)

    if not deduped:
        raise RuntimeError('No financial seed bundle directories found to load')

    return deduped


def _to_financial_period_record(row: dict[str, object]) -> FinancialPeriodRecord:
    return FinancialPeriodRecord(
        company_symbol=str(row['company_symbol']),
        fiscal_year=int(row['fiscal_year']),
        source_domain=str(row['source_domain']),
        period_type=str(row.get('period_type') or 'annual'),
        period_label=str(row['period_label']) if row.get('period_label') else None,
        period_start=_parse_date(row.get('period_start')),
        period_end=_parse_date(row.get('period_end')),
        publication_date=_parse_date(row.get('publication_date')),
        currency=str(row.get('currency') or 'XOF'),
        accounting_standard=str(row['accounting_standard']) if row.get('accounting_standard') else None,
        source_document_id=str(row['source_document_id']) if row.get('source_document_id') else None,
        source_document_url=str(row['source_document_url']) if row.get('source_document_url') else None,
        source_document_title=str(row['source_document_title']) if row.get('source_document_title') else None,
        source_document_date=_parse_date(row.get('source_document_date')),
        extraction_method=str(row['extraction_method']) if row.get('extraction_method') else None,
        coverage_ratio=float(row['coverage_ratio']) if row.get('coverage_ratio') is not None else None,
        quality_flag=str(row.get('quality_flag') or 'reported'),
        metadata_json=row.get('metadata_json') if isinstance(row.get('metadata_json'), dict) else None,
    )


def _to_financial_line_record(row: dict[str, object]) -> FinancialStatementLineRecord:
    return FinancialStatementLineRecord(
        company_symbol=str(row['company_symbol']),
        fiscal_year=int(row['fiscal_year']),
        statement_type=str(row['statement_type']),
        line_code=str(row['line_code']),
        line_label=str(row['line_label']),
        amount=Decimal(str(row['amount'])),
        source_domain=str(row['source_domain']),
        currency=str(row.get('currency') or 'XOF'),
        source_document_id=str(row['source_document_id']) if row.get('source_document_id') else None,
        source_document_url=str(row['source_document_url']) if row.get('source_document_url') else None,
        source_document_title=str(row['source_document_title']) if row.get('source_document_title') else None,
        source_document_date=_parse_date(row.get('source_document_date')),
        quality_flag=str(row.get('quality_flag') or 'reported'),
    )


def _to_dividend_record(row: dict[str, object]) -> DividendRecord:
    return DividendRecord(
        company_symbol=str(row['company_symbol']),
        fiscal_year=int(row['fiscal_year']),
        dividend_per_share=Decimal(str(row['dividend_per_share'])),
        source_domain=str(row['source_domain']),
        dividend_type=str(row.get('dividend_type') or 'final'),
        gross_amount_total=Decimal(str(row['gross_amount_total'])) if row.get('gross_amount_total') is not None else None,
        payout_ratio=float(row['payout_ratio']) if row.get('payout_ratio') is not None else None,
        currency=str(row.get('currency') or 'XOF'),
        declaration_date=_parse_date(row.get('declaration_date')),
        ex_date=_parse_date(row.get('ex_date')),
        record_date=_parse_date(row.get('record_date')),
        payment_date=_parse_date(row.get('payment_date')),
        source_document_id=str(row['source_document_id']) if row.get('source_document_id') else None,
        source_document_url=str(row['source_document_url']) if row.get('source_document_url') else None,
        source_document_title=str(row['source_document_title']) if row.get('source_document_title') else None,
        source_document_date=_parse_date(row.get('source_document_date')),
        quality_flag=str(row.get('quality_flag') or 'reported'),
        notes=str(row['notes']) if row.get('notes') else None,
    )


async def main() -> dict[str, object]:
    args = parse_args()
    input_dirs = _collect_input_dirs(args.input_dirs, args.input_root)

    bundle_payloads: list[dict[str, object]] = []
    for input_dir in input_dirs:
        period_rows = [_to_financial_period_record(row) for row in _read_jsonl(input_dir / 'financial_periods.jsonl')]
        line_rows = [_to_financial_line_record(row) for row in _read_jsonl(input_dir / 'financial_statement_lines.jsonl')]
        dividend_rows = [_to_dividend_record(row) for row in _read_jsonl(input_dir / 'dividends.jsonl')]
        bundle_payloads.append(
            {
                'input_dir': input_dir,
                'period_rows': period_rows,
                'line_rows': line_rows,
                'dividend_rows': dividend_rows,
            }
        )

    session_factory = get_session_factory()
    bundle_summaries: list[dict[str, object]] = []
    total_periods_loaded = 0
    total_lines_loaded = 0
    total_dividends_loaded = 0
    total_period_rows = 0
    total_line_rows = 0
    total_dividend_rows = 0

    async with session_factory() as session:
        await sync_source_registry(session)
        for payload in bundle_payloads:
            period_rows = payload['period_rows']
            line_rows = payload['line_rows']
            dividend_rows = payload['dividend_rows']

            periods_written = await upsert_financial_periods(session, records=period_rows)
            lines_written = await upsert_financial_statement_lines(session, records=line_rows)
            dividends_written = await upsert_dividends(session, records=dividend_rows)

            total_periods_loaded += periods_written
            total_lines_loaded += lines_written
            total_dividends_loaded += dividends_written
            total_period_rows += len(period_rows)
            total_line_rows += len(line_rows)
            total_dividend_rows += len(dividend_rows)

            bundle_summaries.append(
                {
                    'input_dir': str(payload['input_dir']),
                    'financial_periods_loaded': periods_written,
                    'financial_statement_lines_loaded': lines_written,
                    'dividends_loaded': dividends_written,
                    'period_rows_read': len(period_rows),
                    'line_rows_read': len(line_rows),
                    'dividend_rows_read': len(dividend_rows),
                }
            )

    summary = {
        'bundles_loaded': len(bundle_summaries),
        'financial_periods_loaded': total_periods_loaded,
        'financial_statement_lines_loaded': total_lines_loaded,
        'dividends_loaded': total_dividends_loaded,
        'period_rows_read': total_period_rows,
        'line_rows_read': total_line_rows,
        'dividend_rows_read': total_dividend_rows,
        'bundles': bundle_summaries,
    }
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return summary


if __name__ == '__main__':
    asyncio.run(main())
