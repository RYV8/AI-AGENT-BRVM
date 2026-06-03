#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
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
BOA_BRVM_BANK_REPORT_TITLES = _FOUNDATIONAL.BOA_BRVM_BANK_REPORT_TITLES
BOA_BRVM_BANK_REPORT_URLS = _FOUNDATIONAL.BOA_BRVM_BANK_REPORT_URLS
build_boa_brvm_bank_reference_records = _FOUNDATIONAL.build_boa_brvm_bank_reference_records


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Download the official BOA BRVM bank press release and build seed JSONL files')
    parser.add_argument('--symbol', required=True, choices=sorted(BOA_BRVM_BANK_REPORT_URLS), help='Bank symbol to extract (BOAB, BOAC, BOAN)')
    parser.add_argument(
        '--output-dir',
        type=Path,
        default=None,
        help='Directory where the PDF, extracted text, and JSONL seed files will be written',
    )
    parser.add_argument('--force-download', action='store_true', help='Redownload the PDF even if it already exists')
    parser.add_argument('--force-text', action='store_true', help='Re-extract the PDF text even if it already exists')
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


def _extract_publication_date(pdf_path: Path) -> date:
    info_output = _run_command(['pdfinfo', str(pdf_path)])
    preferred_fields = ('CreationDate:', 'ModDate:')
    for field_name in preferred_fields:
        for line in info_output.splitlines():
            if not line.startswith(field_name):
                continue
            parsed = _parse_pdfinfo_date(line)
            if parsed is not None:
                return parsed
    raise RuntimeError('Unable to parse PDF date for BOA BRVM bank press release')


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
    symbol = args.symbol.upper()
    output_dir = args.output_dir or (ROOT / 'storage' / 'raw' / 'normalized' / 'official_seed' / f'{symbol.lower()}_2022_boa_brvm')
    output_dir.mkdir(parents=True, exist_ok=True)

    report_url = BOA_BRVM_BANK_REPORT_URLS[symbol]
    report_title = BOA_BRVM_BANK_REPORT_TITLES[symbol]

    pdf_path = output_dir / f'{symbol.lower()}_2022_boa_brvm_press_release.pdf'
    text_path = output_dir / f'{symbol.lower()}_2022_boa_brvm_press_release.txt'

    if args.force_download or not pdf_path.exists():
        subprocess.run(
            ['wget', '-O', str(pdf_path), '--timeout=30', '--tries=3', '--user-agent=Mozilla/5.0', report_url],
            check=True,
        )

    if args.force_text or not text_path.exists():
        subprocess.run(['pdftotext', '-layout', str(pdf_path), str(text_path)], check=True)

    publication_date = _extract_publication_date(pdf_path)
    report_text = text_path.read_text(encoding='utf-8', errors='replace')
    periods, financial_lines, dividends = build_boa_brvm_bank_reference_records(
        report_text,
        company_symbol=symbol,
        publication_date=publication_date,
        report_url=report_url,
        report_title=report_title,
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
        'symbol': symbol,
        'report_url': report_url,
        'publication_date': publication_date.isoformat(),
        'pdf_path': str(pdf_path),
        'text_path': str(text_path),
        'financial_periods_seeded': len(periods),
        'financial_lines_seeded': len(financial_lines),
        'dividends_seeded': len(dividends),
        'output_dir': str(output_dir),
    }
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return summary


if __name__ == '__main__':
    asyncio.run(main())
