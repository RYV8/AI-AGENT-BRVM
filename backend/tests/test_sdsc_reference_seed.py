from __future__ import annotations

import importlib.util
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / 'scripts' / 'build_sdsc_reference_seed.py'
SPEC = importlib.util.spec_from_file_location('build_sdsc_reference_seed', MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
build_sdsc_reference_seed = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build_sdsc_reference_seed)


def test_build_sdsc_reference_seed_generates_expected_records() -> None:
    periods, lines = build_sdsc_reference_seed.build_sdsc_annual_reference_records()

    assert len(periods) == 2
    assert len(lines) == 18

    assert periods[-1].fiscal_year == 2024
    assert periods[-1].publication_date == date(2025, 8, 29)
    assert periods[-1].accounting_standard == 'SYSCOHADA'
    assert periods[-1].metadata_json == {
        'issuer_symbol': 'SDSC',
        'comparative_value': False,
        'statement_unit': 'thousand_xof',
        'extraction_scope': 'secondary_boc_financial_summary',
    }

    total_assets_2024 = next(item for item in lines if item.line_code == 'total_assets' and item.fiscal_year == 2024)
    assert str(total_assets_2024.amount) == '188126016'

    net_income_2023 = next(item for item in lines if item.line_code == 'net_income' and item.fiscal_year == 2023)
    assert str(net_income_2023.amount) == '17138527'

    dividend_2023 = build_sdsc_reference_seed.build_sdsc_dividend_notice_record(
        fiscal_year=2023,
        notice_url=build_sdsc_reference_seed.SDSC_DIVIDEND_2023_URL,
        notice_title=build_sdsc_reference_seed.SDSC_DIVIDEND_2023_TITLE,
        publication_date=build_sdsc_reference_seed.SDSC_DIVIDEND_2023_DATE,
        payment_date=build_sdsc_reference_seed.SDSC_DIVIDEND_2023_PAYMENT_DATE,
        ex_date=build_sdsc_reference_seed.SDSC_DIVIDEND_2023_EX_DATE,
    )
    assert str(dividend_2023.dividend_per_share) == '92'
    assert str(dividend_2023.gross_amount_total) == '5008048000'
    assert dividend_2023.declaration_date == date(2024, 11, 20)
    assert dividend_2023.payment_date == date(2024, 12, 12)
    assert dividend_2023.ex_date == date(2024, 12, 10)
    assert dividend_2023.payout_ratio == float(Decimal('5008048000') / (Decimal('17138527') * Decimal('1000')))
    assert dividend_2023.notes == 'BRVM notice states 92 FCFA net per action.'

    dividend_2024 = build_sdsc_reference_seed.build_sdsc_dividend_notice_record(
        fiscal_year=2024,
        notice_url=build_sdsc_reference_seed.SDSC_DIVIDEND_2024_URL,
        notice_title=build_sdsc_reference_seed.SDSC_DIVIDEND_2024_TITLE,
        publication_date=build_sdsc_reference_seed.SDSC_DIVIDEND_2024_DATE,
        payment_date=build_sdsc_reference_seed.SDSC_DIVIDEND_2024_PAYMENT_DATE,
        ex_date=build_sdsc_reference_seed.SDSC_DIVIDEND_2024_EX_DATE,
    )
    assert str(dividend_2024.dividend_per_share) == '92'
    assert str(dividend_2024.gross_amount_total) == '5008048000'
    assert dividend_2024.declaration_date == date(2025, 8, 11)
    assert dividend_2024.payment_date == date(2025, 8, 29)
    assert dividend_2024.ex_date == date(2025, 8, 27)
    assert dividend_2024.payout_ratio == float(Decimal('5008048000') / (Decimal('21068974') * Decimal('1000')))
    assert dividend_2024.notes == 'BRVM notice states 92 FCFA net per action.'
