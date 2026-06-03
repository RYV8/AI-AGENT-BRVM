#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / 'backend'
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.ingestion.foundational import (
    SDCC_DIVIDEND_NOTICE_DATE,
    SDCC_REPORT_TITLE,
    SDCC_REPORT_URL,
    build_sdcc_reference_records,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Build reproducible SDCC reference seed JSONL files from stored source documents')
    parser.add_argument(
        '--output-dir',
        type=Path,
        default=ROOT / 'storage' / 'raw' / 'normalized' / 'official_seed' / 'sdcc_2023',
        help='Directory where the seed artifacts will be written',
    )
    parser.add_argument(
        '--report-text',
        type=Path,
        default=ROOT / 'storage' / 'raw' / 'normalized' / 'source_documents' / 'www-richbourse-com' / 'sdcc' / '2024' / 'sodeci-etats-financiers-individuel-et-consolide-exercice-2023-ea572a20-a8fc-429c-bdde-b9aae778cbba_layout.txt',
        help='Stored layout text for the 2023 SODECI financial report',
    )
    parser.add_argument('--publication-date', type=str, default='2024-04-30', help='Override publication date for the report')
    return parser.parse_args()


def _serialize_record(record) -> dict[str, object]:
    payload = {}
    for field_name, value in record.__dict__.items():
        if isinstance(value, date):
            payload[field_name] = value.isoformat()
        elif value is None:
            payload[field_name] = None
        else:
            payload[field_name] = str(value) if field_name in {'amount', 'dividend_per_share', 'gross_amount_total'} else value
    return payload


async def main() -> dict[str, object]:
    args = parse_args()
    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    report_text = args.report_text.read_text(encoding='utf-8', errors='replace')
    publication_date = date.fromisoformat(args.publication_date)

    periods, financial_lines, dividends = build_sdcc_reference_records(
        report_text,
        report_url=SDCC_REPORT_URL,
        report_title=SDCC_REPORT_TITLE,
        publication_date=publication_date,
    )

    artifacts = {
        'financial_periods': output_dir / 'financial_periods.jsonl',
        'financial_statement_lines': output_dir / 'financial_statement_lines.jsonl',
        'dividends': output_dir / 'dividends.jsonl',
    }
    rows_by_file = {
        'financial_periods': periods,
        'financial_statement_lines': financial_lines,
        'dividends': dividends,
    }

    for key, path in artifacts.items():
        with path.open('w', encoding='utf-8') as handle:
            for record in rows_by_file[key]:
                handle.write(json.dumps(_serialize_record(record), ensure_ascii=True) + '\n')

    summary = {
        'report_url': SDCC_REPORT_URL,
        'publication_date': publication_date.isoformat(),
        'dividend_notice_date': SDCC_DIVIDEND_NOTICE_DATE.isoformat(),
        'report_text_path': str(args.report_text),
        'financial_periods_seeded': len(periods),
        'financial_lines_seeded': len(financial_lines),
        'dividends_seeded': len(dividends),
        'output_dir': str(output_dir),
    }
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return summary


if __name__ == '__main__':
    asyncio.run(main())
