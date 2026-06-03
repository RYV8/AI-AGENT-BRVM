from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import date
from decimal import Decimal
from math import sqrt
from statistics import mean

from app.analytics.normalizer import build_financial_inputs
from app.analytics.schemas import (
    AnalysisInput,
    DividendInputs,
    LiquidityInputs,
    SentimentInputs,
    TechnicalInputs,
    ValuationInputs,
)


BANK_SYMBOLS = {'BICC', 'BOAB', 'BOAC', 'BOAN', 'ETIT', 'NSBC', 'SAFC', 'SGBC', 'SIBC'}
TELECOM_SYMBOLS = {'SNTS', 'ONTC', 'ORAC'}
UTILITY_SYMBOLS = {'CIEC', 'SDCC'}
ENERGY_SYMBOLS = {'SHEC', 'TTLC'}
AGRI_SYMBOLS = {'PALC', 'SPHC'}

LINE_CODE_MAP = {
    'revenue': 'revenue',
    'net_banking_income': 'revenue',
    'net_income': 'net_income',
    'net_income_parent': 'net_income',
    'net_income_total': 'net_income',
    'equity': 'equity',
    'total_assets': 'total_assets',
    'operating_income': 'operating_income',
    'gross_operating_income': 'operating_income',
    'customer_loans': 'customer_loans',
    'customer_deposits': 'customer_deposits',
}

REQUIRED_METRICS = (
    'profit_margin',
    'return_on_equity',
    'debt_to_equity',
    'stability_score',
    'sector_relative_percentile',
    'dividend_yield',
    'continuity_ratio',
    'avg_daily_volume',
    'trading_frequency_ratio',
    'depth_score',
    'trend_score',
    'volatility_score',
    'relative_position_score',
)


def _to_float(value: Decimal | float | int | None) -> float | None:
    if value is None:
        return None
    return float(value)


def _safe_div(numerator: float | None, denominator: float | None) -> float | None:
    if numerator is None or denominator in {None, 0.0}:
        return None
    return numerator / denominator


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _mean(values: Iterable[float]) -> float | None:
    seq = [value for value in values]
    if not seq:
        return None
    return mean(seq)


def _company_style(symbol: str, normalized_current: dict[str, float]) -> str:
    if symbol in BANK_SYMBOLS or {'customer_loans', 'customer_deposits'} & normalized_current.keys():
        return 'bank'
    if symbol in TELECOM_SYMBOLS:
        return 'telecom'
    if symbol in UTILITY_SYMBOLS:
        return 'utility'
    if symbol in ENERGY_SYMBOLS:
        return 'energy'
    if symbol in AGRI_SYMBOLS:
        return 'agri'
    return 'industrial'


def _target_pe(style: str) -> float:
    if style == 'bank':
        return 8.0
    if style == 'utility':
        return 10.0
    if style == 'telecom':
        return 12.0
    if style == 'energy':
        return 10.0
    if style == 'agri':
        return 9.0
    return 9.5


def _normalize_yearly_lines(statement_rows: Sequence[object]) -> dict[int, dict[str, float]]:
    years: dict[int, dict[str, float]] = {}
    for row in statement_rows:
        fiscal_year = int(getattr(row, 'fiscal_year'))
        line_code = str(getattr(row, 'line_code')).strip().lower()
        mapped = LINE_CODE_MAP.get(line_code)
        if mapped is None:
            continue

        amount = _to_float(getattr(row, 'amount'))
        if amount is None:
            continue

        years.setdefault(fiscal_year, {})
        years[fiscal_year][mapped] = years[fiscal_year].get(mapped, 0.0) + amount

    for data in years.values():
        total_assets = data.get('total_assets')
        equity = data.get('equity')
        if total_assets is not None and equity not in {None, 0.0}:
            data['debt'] = max(0.0, total_assets - equity)

    return years


def _sorted_prices(price_rows: Sequence[object], *, as_of_date: date | None) -> list[object]:
    rows = [row for row in price_rows if as_of_date is None or getattr(row, 'trade_date') <= as_of_date]
    rows.sort(key=lambda row: getattr(row, 'trade_date'))
    return rows


def _take_tail(values: Sequence[float], size: int) -> list[float]:
    if len(values) <= size:
        return list(values)
    return list(values[-size:])


def _build_liquidity_inputs(price_rows: Sequence[object]) -> tuple[LiquidityInputs, dict[str, float], list[str]]:
    if not price_rows:
        return LiquidityInputs(), {}, ['avg_daily_volume', 'trading_frequency_ratio', 'depth_score']

    tail = list(price_rows[-60:])
    volumes = [float(getattr(row, 'volume') or 0.0) for row in tail]
    traded_values = [
        float(getattr(row, 'value_traded')) if getattr(row, 'value_traded') is not None else float(getattr(row, 'close_price')) * float(getattr(row, 'volume') or 0.0)
        for row in tail
    ]
    avg_daily_volume = _mean(volumes)
    trading_frequency_ratio = sum(1 for value in volumes if value > 0) / len(volumes) if volumes else None
    avg_traded_value = _mean(traded_values)
    depth_score = None if avg_traded_value is None else _clamp(avg_traded_value / 50_000_000.0, 0.0, 1.0)
    is_critical = bool(
        (avg_daily_volume is not None and avg_daily_volume < 2_000)
        or (trading_frequency_ratio is not None and trading_frequency_ratio < 0.25)
    )

    measured = {
        'avg_daily_volume': round(avg_daily_volume, 2) if avg_daily_volume is not None else None,
        'trading_frequency_ratio': round(trading_frequency_ratio, 4) if trading_frequency_ratio is not None else None,
        'depth_score': round(depth_score, 4) if depth_score is not None else None,
    }
    missing = [key for key, value in measured.items() if value is None]
    measured = {key: value for key, value in measured.items() if value is not None}

    return (
        LiquidityInputs(
            avg_daily_volume=avg_daily_volume,
            trading_frequency_ratio=trading_frequency_ratio,
            depth_score=depth_score,
            is_critical=is_critical,
        ),
        measured,
        missing,
    )


def _build_technical_inputs(price_rows: Sequence[object]) -> tuple[TechnicalInputs, dict[str, float | str], list[str]]:
    closes = [float(getattr(row, 'close_price')) for row in price_rows if getattr(row, 'close_price', None) is not None]
    if len(closes) < 20:
        return TechnicalInputs(), {}, ['trend_score', 'volatility_score', 'relative_position_score']

    latest_close = closes[-1]
    sma20 = _mean(_take_tail(closes, 20))
    sma120 = _mean(_take_tail(closes, 120))
    trend_score = None
    if sma20 is not None and sma120 not in {None, 0.0}:
        trend_score = _clamp(0.5 + ((sma20 / sma120) - 1.0) * 2.5, 0.0, 1.0)

    returns: list[float] = []
    for previous, current in zip(closes, closes[1:]):
        if previous:
            returns.append((current / previous) - 1.0)
    annualized_volatility = None
    if returns:
        avg_return = mean(returns)
        variance = sum((value - avg_return) ** 2 for value in returns) / len(returns)
        annualized_volatility = sqrt(variance) * sqrt(252.0)
    volatility_score = None if annualized_volatility is None else _clamp(1.0 - annualized_volatility / 0.6, 0.0, 1.0)

    trailing = _take_tail(closes, 252)
    trailing_low = min(trailing)
    trailing_high = max(trailing)
    relative_position_score = None
    if trailing_high > trailing_low:
        relative_position_score = _clamp((latest_close - trailing_low) / (trailing_high - trailing_low), 0.0, 1.0)

    technical_signal = 'neutral'
    if trend_score is not None and relative_position_score is not None:
        if trend_score >= 0.65 and relative_position_score >= 0.60:
            technical_signal = 'bullish'
        elif trend_score <= 0.35 and relative_position_score <= 0.40:
            technical_signal = 'bearish'

    measured = {
        'trend_score': round(trend_score, 4) if trend_score is not None else None,
        'volatility_score': round(volatility_score, 4) if volatility_score is not None else None,
        'relative_position_score': round(relative_position_score, 4) if relative_position_score is not None else None,
        'technical_signal': technical_signal,
    }
    missing = [key for key in ('trend_score', 'volatility_score', 'relative_position_score') if measured.get(key) is None]

    clean_measured = {key: value for key, value in measured.items() if value is not None}
    return (
        TechnicalInputs(
            trend_score=trend_score,
            volatility_score=volatility_score,
            relative_position_score=relative_position_score,
        ),
        clean_measured,
        missing,
    )


def _latest_dividend(dividends: Sequence[object], current_year: int | None) -> object | None:
    eligible = []
    for row in dividends:
        fiscal_year = int(getattr(row, 'fiscal_year'))
        if current_year is not None and fiscal_year > current_year:
            continue
        eligible.append(row)
    if not eligible:
        return None
    return max(eligible, key=lambda row: (int(getattr(row, 'fiscal_year')), getattr(row, 'payment_date') or date.min))


def _build_dividend_inputs(
    dividends: Sequence[object],
    *,
    current_year: int | None,
    latest_close: float | None,
    current_net_income: float | None,
) -> tuple[DividendInputs, dict[str, float], dict[str, float], list[str], float | None]:
    latest = _latest_dividend(dividends, current_year)
    if latest is None:
        return DividendInputs(), {}, {}, ['dividend_yield', 'payout_ratio', 'growth_years', 'continuity_ratio'], None

    dividend_per_share = _to_float(getattr(latest, 'dividend_per_share'))
    stored_payout_ratio = _to_float(getattr(latest, 'payout_ratio', None))
    gross_amount_total = _to_float(getattr(latest, 'gross_amount_total', None))

    measured: dict[str, float] = {}
    estimated: dict[str, float] = {}

    dividend_yield = _safe_div(dividend_per_share, latest_close)
    if dividend_yield is not None:
        measured['dividend_yield'] = round(dividend_yield, 6)

    payout_ratio = stored_payout_ratio
    if payout_ratio is not None:
        measured['payout_ratio'] = round(payout_ratio, 6)
    elif gross_amount_total is not None and current_net_income not in {None, 0.0}:
        derived = gross_amount_total / current_net_income
        if 0.0 <= derived <= 2.0:
            payout_ratio = derived
            estimated['payout_ratio'] = round(derived, 6)

    positive_dividends = []
    for row in sorted(dividends, key=lambda item: int(getattr(item, 'fiscal_year'))):
        value = _to_float(getattr(row, 'dividend_per_share'))
        if value not in {None, 0.0}:
            positive_dividends.append(row)
    growth_years = None
    continuity_ratio = None
    if positive_dividends:
        years = [int(getattr(row, 'fiscal_year')) for row in positive_dividends]
        growth_years = 1
        for previous, current in zip(reversed(years[:-1]), reversed(years[1:])):
            if current - previous == 1:
                growth_years += 1
            else:
                break
        span = years[-1] - years[0] + 1
        continuity_ratio = len(years) / span if span > 0 else 1.0
        measured['growth_years'] = float(growth_years)
        measured['continuity_ratio'] = round(continuity_ratio, 6)

    missing = [
        key
        for key in ('dividend_yield', 'payout_ratio', 'growth_years', 'continuity_ratio')
        if key not in measured and key not in estimated
    ]

    return (
        DividendInputs(
            dividend_yield=dividend_yield,
            payout_ratio=payout_ratio,
            growth_years=growth_years,
            continuity_ratio=continuity_ratio,
        ),
        measured,
        estimated,
        missing,
        payout_ratio,
    )


def _build_valuation_inputs(
    *,
    symbol: str,
    style: str,
    latest_close: float | None,
    dividend_per_share: float | None,
    payout_ratio: float | None,
    current_net_income: float | None,
    current_equity: float | None,
) -> tuple[ValuationInputs, dict[str, float], dict[str, float], list[str]]:
    measured: dict[str, float] = {}
    estimated: dict[str, float] = {}

    pe_ratio = None
    pb_ratio = None
    margin_of_safety = None
    market_cap_bn_xof = None

    if latest_close not in {None, 0.0} and dividend_per_share not in {None, 0.0} and payout_ratio not in {None, 0.0}:
        earnings_per_share = dividend_per_share / payout_ratio
        if earnings_per_share > 0:
            pe_ratio = latest_close / earnings_per_share
            measured['pe_ratio'] = round(pe_ratio, 4)

    if pe_ratio is not None and current_net_income not in {None, 0.0}:
        market_cap = pe_ratio * current_net_income
        market_cap_bn_xof = market_cap / 1_000_000_000.0
        measured['market_cap_bn_xof'] = round(market_cap_bn_xof, 4)
        if current_equity not in {None, 0.0}:
            pb_ratio = market_cap / current_equity
            measured['pb_ratio'] = round(pb_ratio, 4)
        margin_of_safety = _clamp((_target_pe(style) - pe_ratio) / _target_pe(style), -0.5, 0.5)
        measured['margin_of_safety'] = round(margin_of_safety, 4)

    sector_relative_percentile = 50.0
    if pe_ratio is not None:
        sector_relative_percentile = _clamp((pe_ratio / (_target_pe(style) * 2.0)) * 100.0, 5.0, 95.0)
        measured['sector_relative_percentile'] = round(sector_relative_percentile, 2)
    else:
        estimated['sector_relative_percentile'] = sector_relative_percentile

    missing = [
        key
        for key in ('pe_ratio', 'pb_ratio', 'margin_of_safety')
        if key not in measured and key not in estimated
    ]

    return (
        ValuationInputs(
            pe_ratio=pe_ratio,
            pb_ratio=pb_ratio,
            ev_ebitda=None,
            margin_of_safety=margin_of_safety,
            sector_relative_percentile=sector_relative_percentile,
        ),
        measured,
        estimated,
        missing,
    )


def _growth_capital_score(current: dict[str, float], previous: dict[str, float]) -> float | None:
    growth_rates: list[float] = []
    for key in ('revenue', 'net_income', 'total_assets', 'customer_loans'):
        current_value = current.get(key)
        previous_value = previous.get(key)
        if current_value is None or previous_value in {None, 0.0}:
            continue
        growth_rates.append((current_value / previous_value) - 1.0)
    if not growth_rates:
        return None
    return _clamp(50.0 + mean(growth_rates) * 120.0, 0.0, 100.0)


def _weighted_coverage(*, measured: set[str], estimated: set[str]) -> float:
    total = len(REQUIRED_METRICS)
    if total == 0:
        return 1.0
    score = len(measured) + len(estimated) * 0.5
    return round(score / total, 4)


def build_analysis_input_from_records(
    *,
    symbol: str,
    statement_rows: Sequence[object],
    dividends: Sequence[object],
    price_rows: Sequence[object],
    as_of_date: date | None = None,
) -> AnalysisInput:
    yearly = _normalize_yearly_lines(statement_rows)
    current_year = max(yearly) if yearly else None
    previous_year = None
    if current_year is not None:
        previous_candidates = [year for year in yearly if year < current_year]
        if previous_candidates:
            previous_year = max(previous_candidates)

    current = dict(yearly.get(current_year, {})) if current_year is not None else {}
    previous = dict(yearly.get(previous_year, {})) if previous_year is not None else {}
    style = _company_style(symbol, current)

    financial = build_financial_inputs(current, previous)

    prices = _sorted_prices(price_rows, as_of_date=as_of_date)
    latest_close = float(getattr(prices[-1], 'close_price')) if prices else None

    financial_measured = {
        key: round(value, 6)
        for key, value in {
            'profit_margin': financial.profit_margin,
            'return_on_equity': financial.return_on_equity,
            'debt_to_equity': financial.debt_to_equity,
            'stability_score': financial.stability_score,
        }.items()
        if value is not None
    }

    liquidity, liquidity_measured, liquidity_missing = _build_liquidity_inputs(prices)
    technical, technical_measured, technical_missing = _build_technical_inputs(prices)

    dividend_inputs, dividend_measured, dividend_estimated, dividend_missing, payout_ratio = _build_dividend_inputs(
        dividends,
        current_year=current_year,
        latest_close=latest_close,
        current_net_income=current.get('net_income'),
    )
    latest_dividend = _latest_dividend(dividends, current_year)
    latest_dividend_per_share = _to_float(getattr(latest_dividend, 'dividend_per_share')) if latest_dividend is not None else None

    valuation, valuation_measured, valuation_estimated, valuation_missing = _build_valuation_inputs(
        symbol=symbol,
        style=style,
        latest_close=latest_close,
        dividend_per_share=latest_dividend_per_share,
        payout_ratio=payout_ratio,
        current_net_income=current.get('net_income'),
        current_equity=current.get('equity'),
    )

    growth_capital = _growth_capital_score(current, previous)

    measured_fields: dict[str, float | int | str] = {
        **financial_measured,
        **liquidity_measured,
        **technical_measured,
        **dividend_measured,
        **valuation_measured,
    }
    estimated_fields: dict[str, float | int | str] = {
        **dividend_estimated,
        **valuation_estimated,
    }

    if current_year is not None:
        measured_fields['fiscal_year'] = current_year
    if latest_close is not None:
        measured_fields['latest_close'] = round(latest_close, 4)
    if growth_capital is not None:
        measured_fields['growth_capital_score'] = round(growth_capital, 4)

    if style == 'telecom':
        estimated_fields.setdefault('lynch_category', 'stalwart')
        estimated_fields.setdefault('moat_description', 'Actif telecom defensif avec historique BRVM profond.')
    elif style == 'utility':
        estimated_fields.setdefault('lynch_category', 'slow_grower')
        estimated_fields.setdefault('moat_description', 'Activite regulee et defensive avec profil de rendement stable.')
    elif style == 'bank':
        estimated_fields.setdefault('lynch_category', 'stalwart')
        estimated_fields.setdefault('moat_description', 'Banque regionale liquide avec fondamentaux suivables.')

    measured_metric_keys = {key for key in measured_fields if key in REQUIRED_METRICS}
    estimated_metric_keys = {key for key in estimated_fields if key in REQUIRED_METRICS}
    data_coverage = _weighted_coverage(measured=measured_metric_keys, estimated=estimated_metric_keys)

    missing_fields = sorted(
        {
            *[key for key in ('profit_margin', 'return_on_equity', 'debt_to_equity', 'stability_score') if key not in financial_measured],
            *liquidity_missing,
            *technical_missing,
            *dividend_missing,
            *valuation_missing,
        }
    )

    accounting_incoherence = bool(
        current.get('total_assets') is not None
        and current.get('equity') is not None
        and current['total_assets'] < current['equity']
    )
    if payout_ratio is not None and (payout_ratio < 0 or payout_ratio > 1.5):
        accounting_incoherence = True

    return AnalysisInput(
        symbol=symbol,
        data_coverage=data_coverage,
        financial=financial,
        valuation=valuation,
        dividend=dividend_inputs,
        liquidity=liquidity,
        technical=technical,
        sentiment=SentimentInputs(sentiment_score=None, recency_days=None),
        growth_capital_score=growth_capital,
        accounting_incoherence=accounting_incoherence,
        governance_red_flag=False,
        measured_fields=measured_fields,
        estimated_fields=estimated_fields,
        missing_fields=missing_fields,
    )
