#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import shutil
import sys
import types as python_types
from dataclasses import replace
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
_build_notice_dividend_record = _FOUNDATIONAL._build_notice_dividend_record

BOAC_DIVIDEND_NOTICE_PDF_PATH = ROOT / 'storage' / 'raw' / 'normalized' / 'source_documents' / 'www-richbourse-com' / 'boac' / '2026' / 'boa-cote-d-ivoire-paiement-de-dividendes-exercice-2025-aff492ec-12e3-40df-9f41-ffeeec62a504.pdf'
BOAC_DIVIDEND_NOTICE_TEXT_PATH = ROOT / 'storage' / 'raw' / 'normalized' / 'source_documents' / 'www-richbourse-com' / 'boac' / '2026' / 'boa-cote-d-ivoire-paiement-de-dividendes-exercice-2025-aff492ec-12e3-40df-9f41-ffeeec62a504_layout.txt'
BOAC_DIVIDEND_NOTICE_URL = 'https://www.richbourse.com/common/actualite/afficher-fichier/17-04-2026-boa-cote-divoire-paiement-de-dividendes-exercice-2025'
BOAC_DIVIDEND_NOTICE_TITLE = "BOA CÔTE D'IVOIRE : Paiement de dividendes - Exercice 2025"
BOAC_DIVIDEND_NOTICE_DATE = date(2026, 4, 17)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Build the BOAC 2025 dividend notice seed JSONL file')
    parser.add_argument(
        '--output-dir',
        type=Path,
        default=ROOT / 'storage' / 'raw' / 'normalized' / 'official_seed' / 'boac_2025_dividend_notice',
        help='Directory where the PDF, extracted text, and JSONL seed files will be written',
    )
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


def build_boac_dividend_notice_record(notice_text: str):
    record = _build_notice_dividend_record(
        company_symbol='BOAC',
        company_aliases=(
            'BOAC',
            'BOA CI',
            'BOA-CI',
            'BOA COTE D IVOIRE',
            'BANK OF AFRICA COTE D IVOIRE',
            'BANK OF AFRICA - COTE D IVOIRE',
            'BANK OF AFRICA COTE DIVOIRE',
        ),
        fiscal_year=2025,
        notice_text=notice_text,
        source_domain='richbourse.com',
        source_document_title=BOAC_DIVIDEND_NOTICE_TITLE,
        source_document_url=BOAC_DIVIDEND_NOTICE_URL,
        notes='BRVM notice states 594,528 FCFA net per action.',
    )
    return replace(
        record,
        declaration_date=BOAC_DIVIDEND_NOTICE_DATE,
        source_document_date=BOAC_DIVIDEND_NOTICE_DATE,
    )


async def main() -> dict[str, object]:
    args = parse_args()
    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    if BOAC_DIVIDEND_NOTICE_PDF_PATH.exists():
        shutil.copyfile(BOAC_DIVIDEND_NOTICE_PDF_PATH, output_dir / BOAC_DIVIDEND_NOTICE_PDF_PATH.name)
    shutil.copyfile(BOAC_DIVIDEND_NOTICE_TEXT_PATH, output_dir / BOAC_DIVIDEND_NOTICE_TEXT_PATH.name)

    notice_text = BOAC_DIVIDEND_NOTICE_TEXT_PATH.read_text(encoding='utf-8', errors='replace')
    dividend = build_boac_dividend_notice_record(notice_text)

    dividends_path = output_dir / 'dividends.jsonl'
    with dividends_path.open('w', encoding='utf-8') as handle:
        handle.write(json.dumps(_serialize_record(dividend), ensure_ascii=True) + '\n')

    summary = {
        'notice_pdf_path': str(BOAC_DIVIDEND_NOTICE_PDF_PATH),
        'notice_text_path': str(BOAC_DIVIDEND_NOTICE_TEXT_PATH),
        'source_document_url': BOAC_DIVIDEND_NOTICE_URL,
        'source_document_title': BOAC_DIVIDEND_NOTICE_TITLE,
        'dividends_seeded': 1,
        'output_dir': str(output_dir),
    }
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return summary


if __name__ == '__main__':
    asyncio.run(main())
