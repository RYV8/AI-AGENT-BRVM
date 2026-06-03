#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import sys
from dataclasses import asdict
from datetime import date
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / 'backend'
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.ingestion.types import DividendRecord, FinancialPeriodRecord, FinancialStatementLineRecord

SDSC_SYMBOL = 'SDSC'
SDSC_REPORT_URL = 'https://www.richbourse.com/common/actualite/afficher-fichier/29-08-2025-africa-global-logistics-ci-etats-financiers-exercice-2024'
SDSC_REPORT_TITLE = "AFRICA GLOBAL LOGISTICS CI : Etats financiers - Exercice 2024"
SDSC_REPORT_DATE = date(2025, 8, 29)

SDSC_DIVIDEND_2023_URL = 'https://www.richbourse.com/common/actualite/afficher-fichier/20-11-2024-africa-global-logistics-ci-paiement-de-dividendes-exercice-2023'
SDSC_DIVIDEND_2023_TITLE = 'AFRICA GLOBAL LOGISTICS CI : Paiement de dividendes Exercice 2023'
SDSC_DIVIDEND_2023_DATE = date(2024, 11, 20)
SDSC_DIVIDEND_2023_PAYMENT_DATE = date(2024, 12, 12)
SDSC_DIVIDEND_2023_EX_DATE = date(2024, 12, 10)

SDSC_DIVIDEND_2024_URL = 'https://www.richbourse.com/common/actualite/afficher-fichier/11-08-2025-africa-global-logistics-ci-paiement-de-dividendes-exercice-2024'
SDSC_DIVIDEND_2024_TITLE = 'AFRICA GLOBAL LOGISTICS CI : Paiement de dividendes Exercice 2024'
SDSC_DIVIDEND_2024_DATE = date(2025, 8, 11)
SDSC_DIVIDEND_2024_PAYMENT_DATE = date(2025, 8, 29)
SDSC_DIVIDEND_2024_EX_DATE = date(2025, 8, 27)

SDSC_NET_INCOME_THOUSANDS_BY_YEAR = {
    2023: Decimal('17138527'),
    2024: Decimal('21068974'),
}
SDSC_DIVIDEND_PER_SHARE = Decimal('92')
SDSC_GROSS_DISTRIBUTION = Decimal('5008048000')


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Build SDSC official seed bundles')
    parser.add_argument(
        '--annual-output-dir',
        type=Path,
        default=ROOT / 'storage' / 'raw' / 'normalized' / 'official_seed' / 'sdsc_2024',
        help='Directory for the annual report bundle',
    )
    parser.add_argument(
        '--dividend-2023-output-dir',
        type=Path,
        default=ROOT / 'storage' / 'raw' / 'normalized' / 'official_seed' / 'sdsc_2023_dividend_notice',
        help='Directory for the 2023 dividend notice bundle',
    )
    parser.add_argument(
        '--dividend-2024-output-dir',
        type=Path,
        default=ROOT / 'storage' / 'raw' / 'normalized' / 'official_seed' / 'sdsc_2024_dividend_notice',
        help='Directory for the 2024 dividend notice bundle',
    )
    parser.add_argument('--force-download', action='store_true', help='Redownload PDFs even if they already exist')
    parser.add_argument('--force-text', action='store_true', help='Re-extract layout text even if it already exists')
    return parser.parse_args()


def _run_command(args: list[str]) -> str:
    completed = subprocess.run(args, check=True, capture_output=True, text=True)
    return completed.stdout


def _download_pdf(url: str, target_path: Path, *, force_download: bool) -> None:
    if target_path.exists() and not force_download:
        return

    target_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ['curl', '-L', '--fail', '--silent', '--show-error', '--max-time', '180', '-o', str(target_path), url],
        check=True,
    )


def _extract_layout_text(pdf_path: Path, text_path: Path, *, force_text: bool) -> None:
    if text_path.exists() and not force_text:
        return

    text_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['pdftotext', '-layout', str(pdf_path), str(text_path)], check=True)


def _serialize_record(record) -> dict[str, object]:
    payload: dict[str, object] = {}
    for field_name, value in asdict(record).items():
        if isinstance(value, date):
            payload[field_name] = value.isoformat()
        elif isinstance(value, Decimal):
            payload[field_name] = str(value)
        else:
            payload[field_name] = value
    return payload


def _write_jsonl(path: Path, records: list[object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8') as handle:
        for record in records:
            handle.write(json.dumps(_serialize_record(record), ensure_ascii=True) + '\n')


def build_sdsc_annual_reference_records() -> tuple[list[FinancialPeriodRecord], list[FinancialStatementLineRecord]]:
    fiscal_years = [2023, 2024]
    statement_rows = {
        'total_assets': ('balance_sheet', 'Total actif', [Decimal('157733319'), Decimal('188126016')]),
        'equity': ('balance_sheet', 'Situation nette', [Decimal('61034257'), Decimal('77095183')]),
        'revenue': ('income_statement', "Chiffre d'affaires", [Decimal('82623385'), Decimal('85643038')]),
        'value_added': ('income_statement', 'Valeur ajoutee', [Decimal('39345997'), Decimal('38987160')]),
        'gross_operating_income': ('income_statement', "Excedent brut d'exploitation", [Decimal('7030860'), Decimal('4585288')]),
        'operating_income': ('income_statement', "Resultat d'exploitation", [Decimal('547366'), Decimal('941676')]),
        'financial_result': ('income_statement', 'Resultat financier', [Decimal('18067303'), Decimal('20870055')]),
        'ordinary_activities_result': ('income_statement', 'Resultat des activites ordinaires', [Decimal('18614670'), Decimal('21811731')]),
        'net_income': ('income_statement', 'Resultat net', [Decimal('17138527'), Decimal('21068974')]),
    }

    periods: list[FinancialPeriodRecord] = []
    lines: list[FinancialStatementLineRecord] = []

    for fiscal_year in fiscal_years:
        periods.append(
            FinancialPeriodRecord(
                company_symbol=SDSC_SYMBOL,
                fiscal_year=fiscal_year,
                source_domain='richbourse.com',
                period_type='annual',
                period_label=f'FY {fiscal_year}',
                period_start=date(fiscal_year, 1, 1),
                period_end=date(fiscal_year, 12, 31),
                publication_date=SDSC_REPORT_DATE,
                accounting_standard='SYSCOHADA',
                source_document_url=SDSC_REPORT_URL,
                source_document_title=SDSC_REPORT_TITLE,
                source_document_date=SDSC_REPORT_DATE,
                extraction_method='secondary_pdf_text_extraction',
                coverage_ratio=0.6,
                quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                metadata_json={
                    'issuer_symbol': SDSC_SYMBOL,
                    'comparative_value': fiscal_year != 2024,
                    'statement_unit': 'thousand_xof',
                    'extraction_scope': 'secondary_boc_financial_summary',
                },
            )
        )

    for line_code, (statement_type, line_label, values) in statement_rows.items():
        for fiscal_year, amount in zip(fiscal_years, values):
            lines.append(
                FinancialStatementLineRecord(
                    company_symbol=SDSC_SYMBOL,
                    fiscal_year=fiscal_year,
                    statement_type=statement_type,
                    line_code=line_code,
                    line_label=line_label,
                    amount=amount,
                    source_domain='richbourse.com',
                    source_document_url=SDSC_REPORT_URL,
                    source_document_title=SDSC_REPORT_TITLE,
                    source_document_date=SDSC_REPORT_DATE,
                    quality_flag='reported' if fiscal_year == 2024 else 'reported_comparative',
                )
            )

    return periods, lines


def build_sdsc_dividend_notice_record(
    *,
    fiscal_year: int,
    notice_url: str,
    notice_title: str,
    publication_date: date,
    payment_date: date,
    ex_date: date,
) -> DividendRecord:
    net_income_thousands = SDSC_NET_INCOME_THOUSANDS_BY_YEAR[fiscal_year]
    payout_ratio = float(SDSC_GROSS_DISTRIBUTION / (net_income_thousands * Decimal('1000')))

    return DividendRecord(
        company_symbol=SDSC_SYMBOL,
        fiscal_year=fiscal_year,
        dividend_per_share=SDSC_DIVIDEND_PER_SHARE,
        source_domain='richbourse.com',
        dividend_type='final',
        gross_amount_total=SDSC_GROSS_DISTRIBUTION,
        payout_ratio=payout_ratio,
        currency='XOF',
        declaration_date=publication_date,
        ex_date=ex_date,
        payment_date=payment_date,
        source_document_url=notice_url,
        source_document_title=notice_title,
        source_document_date=publication_date,
        quality_flag='reported',
        notes='BRVM notice states 92 FCFA net per action.',
    )


def _build_bundle(
    *,
    pdf_url: str,
    pdf_name: str,
    text_name: str,
    output_dir: Path,
    force_download: bool,
    force_text: bool,
    records_by_file: dict[str, list[object]],
) -> dict[str, object]:
    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = output_dir / pdf_name
    text_path = output_dir / text_name

    _download_pdf(pdf_url, pdf_path, force_download=force_download)
    _extract_layout_text(pdf_path, text_path, force_text=force_text)

    for file_name, records in records_by_file.items():
        _write_jsonl(output_dir / file_name, records)

    return {
        'pdf_path': str(pdf_path),
        'text_path': str(text_path),
        'records': {file_name: len(records) for file_name, records in records_by_file.items()},
    }


async def main() -> dict[str, object]:
    args = parse_args()

    annual_periods, annual_lines = build_sdsc_annual_reference_records()
    annual_bundle = _build_bundle(
        pdf_url=SDSC_REPORT_URL,
        pdf_name='sdsc_2024_financial_report.pdf',
        text_name='sdsc_2024_financial_report_layout.txt',
        output_dir=args.annual_output_dir,
        force_download=args.force_download,
        force_text=args.force_text,
        records_by_file={
            'financial_periods.jsonl': annual_periods,
            'financial_statement_lines.jsonl': annual_lines,
        },
    )

    dividend_2023 = build_sdsc_dividend_notice_record(
        fiscal_year=2023,
        notice_url=SDSC_DIVIDEND_2023_URL,
        notice_title=SDSC_DIVIDEND_2023_TITLE,
        publication_date=SDSC_DIVIDEND_2023_DATE,
        payment_date=SDSC_DIVIDEND_2023_PAYMENT_DATE,
        ex_date=SDSC_DIVIDEND_2023_EX_DATE,
    )
    dividend_2023_bundle = _build_bundle(
        pdf_url=SDSC_DIVIDEND_2023_URL,
        pdf_name='sdsc_2023_dividend_notice.pdf',
        text_name='sdsc_2023_dividend_notice_layout.txt',
        output_dir=args.dividend_2023_output_dir,
        force_download=args.force_download,
        force_text=args.force_text,
        records_by_file={
            'dividends.jsonl': [dividend_2023],
        },
    )

    dividend_2024 = build_sdsc_dividend_notice_record(
        fiscal_year=2024,
        notice_url=SDSC_DIVIDEND_2024_URL,
        notice_title=SDSC_DIVIDEND_2024_TITLE,
        publication_date=SDSC_DIVIDEND_2024_DATE,
        payment_date=SDSC_DIVIDEND_2024_PAYMENT_DATE,
        ex_date=SDSC_DIVIDEND_2024_EX_DATE,
    )
    dividend_2024_bundle = _build_bundle(
        pdf_url=SDSC_DIVIDEND_2024_URL,
        pdf_name='sdsc_2024_dividend_notice.pdf',
        text_name='sdsc_2024_dividend_notice_layout.txt',
        output_dir=args.dividend_2024_output_dir,
        force_download=args.force_download,
        force_text=args.force_text,
        records_by_file={
            'dividends.jsonl': [dividend_2024],
        },
    )

    summary = {
        'annual_bundle': {
            'output_dir': str(args.annual_output_dir),
            'publication_date': SDSC_REPORT_DATE.isoformat(),
            'financial_periods': len(annual_periods),
            'financial_statement_lines': len(annual_lines),
            **annual_bundle,
        },
        'dividend_2023_bundle': {
            'output_dir': str(args.dividend_2023_output_dir),
            'publication_date': SDSC_DIVIDEND_2023_DATE.isoformat(),
            'dividends': 1,
            **dividend_2023_bundle,
        },
        'dividend_2024_bundle': {
            'output_dir': str(args.dividend_2024_output_dir),
            'publication_date': SDSC_DIVIDEND_2024_DATE.isoformat(),
            'dividends': 1,
            **dividend_2024_bundle,
        },
    }
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return summary


if __name__ == '__main__':
    asyncio.run(main())
