#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import types as python_types
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / 'backend'


def _load_foundational_module():
    app_package = sys.modules.setdefault('app', python_types.ModuleType('app'))
    if not getattr(app_package, '__path__', None):
        app_package.__path__ = [str(BACKEND / 'app')]

    ingestion_package = sys.modules.setdefault('app.ingestion', python_types.ModuleType('app.ingestion'))
    if not getattr(ingestion_package, '__path__', None):
        ingestion_package.__path__ = [str(BACKEND / 'app' / 'ingestion')]

    module_paths = {
        'app.ingestion.types': BACKEND / 'app' / 'ingestion' / 'types.py',
        'app.ingestion.foundational': BACKEND / 'app' / 'ingestion' / 'foundational.py',
    }

    for module_name, module_path in module_paths.items():
        if module_name in sys.modules:
            continue
        spec = importlib.util.spec_from_file_location(module_name, module_path)
        if spec is None or spec.loader is None:
            raise RuntimeError(f'Unable to load module spec for {module_name}')
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)

    return sys.modules['app.ingestion.foundational']


_FOUNDATIONAL = _load_foundational_module()
SPHC_REPORT_TITLE = _FOUNDATIONAL.SPHC_REPORT_TITLE
SPHC_REPORT_URL = _FOUNDATIONAL.SPHC_REPORT_URL
SPHC_DIVIDEND_NOTICE_TITLE = _FOUNDATIONAL.SPHC_DIVIDEND_NOTICE_TITLE
SPHC_DIVIDEND_NOTICE_URL = _FOUNDATIONAL.SPHC_DIVIDEND_NOTICE_URL
SPHC_DIVIDEND_NOTICE_DATE = _FOUNDATIONAL.SPHC_DIVIDEND_NOTICE_DATE
build_sphc_reference_records = _FOUNDATIONAL.build_sphc_reference_records


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Download the RichBourse SAPH CI 2025 report and build seed JSONL files')
    parser.add_argument(
        '--output-dir',
        type=Path,
        default=ROOT / 'storage' / 'raw' / 'normalized' / 'official_seed' / 'sphc_2025',
        help='Directory where the PDFs, extracted text, and JSONL seed files will be written',
    )
    parser.add_argument(
        '--input-pdf',
        type=Path,
        default=None,
        help='Optional already-materialized financial report PDF copied into the output directory instead of downloading again.',
    )
    parser.add_argument(
        '--dividend-notice-pdf',
        type=Path,
        default=None,
        help='Optional already-materialized BRVM dividend bulletin copied into the output directory instead of downloading again.',
    )
    parser.add_argument('--force-download', action='store_true', help='Redownload the financial report PDF even if it already exists')
    parser.add_argument('--force-text', action='store_true', help='Re-extract the financial report text even if it already exists')
    parser.add_argument('--force-notice-download', action='store_true', help='Redownload the dividend bulletin PDF even if it already exists')
    parser.add_argument('--force-notice-text', action='store_true', help='Re-extract the dividend bulletin text even if it already exists')
    return parser.parse_args()


def _run_command(args: list[str]) -> str:
    completed = subprocess.run(args, check=True, capture_output=True, text=True)
    return completed.stdout


def _parse_pdfinfo_date(line: str) -> date | None:
    parts = line.split(':', 1)[1].strip().split()
    if len(parts) < 4:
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
    month = month_lookup.get(parts[1])
    if month is None:
        return None

    year_index = 4 if len(parts) >= 5 and ':' in parts[3] else 3
    try:
        return date(int(parts[year_index]), month, int(parts[2]))
    except ValueError:
        return None


def _extract_publication_date_from_report_url(report_url: str) -> date | None:
    match = re.search(r'/(\d{2})-(\d{2})-(\d{4})-', report_url)
    if match is None:
        return None
    day, month, year = match.groups()
    return date(int(year), int(month), int(day))


def _extract_publication_date(pdf_path: Path, report_url: str) -> date:
    url_date = _extract_publication_date_from_report_url(report_url)
    if url_date is not None:
        return url_date

    info_output = _run_command(['pdfinfo', str(pdf_path)])
    preferred_fields = ('CreationDate:', 'ModDate:')
    for field_name in preferred_fields:
        for line in info_output.splitlines():
            if not line.startswith(field_name):
                continue
            parsed = _parse_pdfinfo_date(line)
            if parsed is not None:
                return parsed
    raise RuntimeError('Unable to parse publication date for SPHC RichBourse report')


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

    report_pdf_path = output_dir / 'sphc_2025_financial_report.pdf'
    report_text_path = output_dir / 'sphc_2025_financial_report_layout.txt'
    dividend_pdf_path = output_dir / 'sphc_2024_dividend_notice.pdf'
    dividend_text_path = output_dir / 'sphc_2024_dividend_notice_layout.txt'

    input_pdf = args.input_pdf.resolve() if args.input_pdf is not None else None
    input_notice_pdf = args.dividend_notice_pdf.resolve() if args.dividend_notice_pdf is not None else None

    if input_pdf is not None:
        shutil.copyfile(input_pdf, report_pdf_path)
    if input_notice_pdf is not None:
        shutil.copyfile(input_notice_pdf, dividend_pdf_path)

    if input_pdf is None and (args.force_download or not report_pdf_path.exists()):
        subprocess.run(
            ['curl', '-L', '--fail', '--silent', '--show-error', '--max-time', '300', '-o', str(report_pdf_path), SPHC_REPORT_URL],
            check=True,
        )

    if input_notice_pdf is None and (args.force_notice_download or not dividend_pdf_path.exists()):
        subprocess.run(
            ['curl', '-L', '--fail', '--silent', '--show-error', '--max-time', '300', '-o', str(dividend_pdf_path), SPHC_DIVIDEND_NOTICE_URL],
            check=True,
        )

    if args.force_text or not report_text_path.exists():
        subprocess.run(['pdftotext', '-layout', str(report_pdf_path), str(report_text_path)], check=True)
    if args.force_notice_text or not dividend_text_path.exists():
        subprocess.run(['pdftotext', '-layout', str(dividend_pdf_path), str(dividend_text_path)], check=True)

    publication_date = _extract_publication_date(report_pdf_path, SPHC_REPORT_URL)
    report_text = report_text_path.read_text(encoding='utf-8', errors='replace')
    dividend_notice_text = dividend_text_path.read_text(encoding='utf-8', errors='replace')
    periods, financial_lines, dividends = build_sphc_reference_records(
        report_text,
        report_url=SPHC_REPORT_URL,
        report_title=SPHC_REPORT_TITLE,
        publication_date=publication_date,
        dividend_notice_text=dividend_notice_text,
        dividend_notice_url=SPHC_DIVIDEND_NOTICE_URL,
        dividend_notice_title=SPHC_DIVIDEND_NOTICE_TITLE,
        dividend_notice_date=SPHC_DIVIDEND_NOTICE_DATE,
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

    for key, file_path in artifacts.items():
        with file_path.open('w', encoding='utf-8') as handle:
            for record in rows_by_file[key]:
                handle.write(json.dumps(_serialize_record(record), ensure_ascii=True) + '\n')

    summary = {
        'report_url': SPHC_REPORT_URL,
        'publication_date': publication_date.isoformat(),
        'pdf_path': str(report_pdf_path),
        'text_path': str(report_text_path),
        'dividend_notice_url': SPHC_DIVIDEND_NOTICE_URL,
        'dividend_notice_pdf_path': str(dividend_pdf_path),
        'dividend_notice_text_path': str(dividend_text_path),
        'financial_periods_seeded': len(periods),
        'financial_lines_seeded': len(financial_lines),
        'dividends_seeded': len(dividends),
        'output_dir': str(output_dir),
    }
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return summary


if __name__ == '__main__':
    asyncio.run(main())
