from __future__ import annotations

from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from app.analytics.pipeline import build_analysis_input_from_records


def _statement(symbol: str, year: int, line_code: str, amount: str):
    return SimpleNamespace(
        company_symbol=symbol,
        fiscal_year=year,
        line_code=line_code,
        amount=Decimal(amount),
    )


def _price(symbol: str, trade_date: date, close_price: str, volume: int, value_traded: str):
    return SimpleNamespace(
        company_symbol=symbol,
        trade_date=trade_date,
        close_price=Decimal(close_price),
        volume=volume,
        value_traded=Decimal(value_traded),
    )


def _dividend(symbol: str, fiscal_year: int, per_share: str, payout_ratio: float, gross_amount_total: str):
    return SimpleNamespace(
        company_symbol=symbol,
        fiscal_year=fiscal_year,
        dividend_per_share=Decimal(per_share),
        payout_ratio=payout_ratio,
        gross_amount_total=Decimal(gross_amount_total),
        payment_date=date(fiscal_year + 1, 7, 1),
    )


def test_build_analysis_input_from_records_derives_core_metrics() -> None:
    statement_rows = [
        _statement('SGBC', 2023, 'net_banking_income', '253286'),
        _statement('SGBC', 2023, 'net_income', '97230'),
        _statement('SGBC', 2023, 'equity', '403973'),
        _statement('SGBC', 2023, 'total_assets', '3437669'),
        _statement('SGBC', 2024, 'net_banking_income', '263207'),
        _statement('SGBC', 2024, 'net_income', '101228'),
        _statement('SGBC', 2024, 'equity', '451721'),
        _statement('SGBC', 2024, 'total_assets', '3614195'),
        _statement('SGBC', 2024, 'customer_loans', '2474604'),
        _statement('SGBC', 2024, 'customer_deposits', '2747507'),
        _statement('SGBC', 2024, 'operating_income', '127248'),
    ]
    dividends = [
        _dividend('SGBC', 2024, '1863', 0.5725, '57959997930'),
    ]
    prices = [
        _price('SGBC', date(2026, 1, day), str(20000 + day * 10), 15000 + day * 100, '350000000')
        for day in range(1, 31)
    ]

    payload = build_analysis_input_from_records(
        symbol='SGBC',
        statement_rows=statement_rows,
        dividends=dividends,
        price_rows=prices,
        as_of_date=date(2026, 1, 30),
    )

    assert payload.data_coverage >= 0.6
    assert payload.financial.profit_margin is not None
    assert payload.financial.return_on_equity is not None
    assert payload.dividend.dividend_yield is not None
    assert payload.valuation.pe_ratio is not None
    assert payload.valuation.pb_ratio is not None
    assert payload.liquidity.avg_daily_volume is not None
    assert payload.technical.trend_score is not None
    assert payload.measured_fields['technical_signal'] in {'bullish', 'neutral', 'bearish'}


def test_build_analysis_input_from_records_keeps_price_only_company_insufficient() -> None:
    prices = [
        _price('ORAC', date(2026, 2, day), str(12000 + day), 500 + day, '12000000')
        for day in range(1, 26)
    ]

    payload = build_analysis_input_from_records(
        symbol='ORAC',
        statement_rows=[],
        dividends=[],
        price_rows=prices,
        as_of_date=date(2026, 2, 25),
    )

    assert payload.data_coverage < 0.6
    assert 'profit_margin' in payload.missing_fields
    assert payload.liquidity.avg_daily_volume is not None


def test_build_analysis_input_from_records_treats_safc_as_bank_style() -> None:
    statement_rows = [
        _statement('SAFC', 2023, 'net_banking_income', '3693'),
        _statement('SAFC', 2023, 'net_income', '-579'),
        _statement('SAFC', 2023, 'equity', '5380'),
        _statement('SAFC', 2023, 'total_assets', '70073'),
        _statement('SAFC', 2024, 'net_banking_income', '3980'),
        _statement('SAFC', 2024, 'net_income', '-165'),
        _statement('SAFC', 2024, 'equity', '5215'),
        _statement('SAFC', 2024, 'total_assets', '74195'),
    ]

    payload = build_analysis_input_from_records(
        symbol='SAFC',
        statement_rows=statement_rows,
        dividends=[],
        price_rows=[],
        as_of_date=date(2026, 2, 25),
    )

    assert payload.estimated_fields['lynch_category'] == 'stalwart'
    assert payload.estimated_fields['moat_description'] == 'Banque regionale liquide avec fondamentaux suivables.'
