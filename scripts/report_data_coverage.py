#!/usr/bin/env python3
from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import func, select, text

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / 'backend'
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.db.models import (
    CompanyAlias,
    Dividend,
    FinancialPeriod,
    FinancialStatementLine,
    IngestionGap,
    ListedCompany,
    MarketCalendar,
    MarketPriceDaily,
    SourceDocument,
    SourceRegistry,
)
from app.db.session import get_session_factory


def _coverage_block(row_count: int, company_count: int, company_total: int) -> dict[str, object]:
    ratio = round(company_count / company_total, 4) if company_total else 0.0
    return {
        'rows': row_count,
        'companies_covered': company_count,
        'company_coverage_ratio': ratio,
    }


async def _group_counts(session, model, symbol_column_name: str) -> dict[str, int]:
    symbol_column = getattr(model, symbol_column_name)
    rows = await session.execute(
        select(symbol_column, func.count())
        .where(symbol_column.is_not(None))
        .group_by(symbol_column)
    )
    return {str(symbol): int(count) for symbol, count in rows.all() if symbol is not None}


async def _group_years(session, model, symbol_column_name: str, year_column_name: str) -> dict[str, list[int]]:
    symbol_column = getattr(model, symbol_column_name)
    year_column = getattr(model, year_column_name)
    rows = await session.execute(
        select(symbol_column, year_column)
        .where(symbol_column.is_not(None))
        .group_by(symbol_column, year_column)
    )
    grouped: dict[str, set[int]] = {}
    for symbol, fiscal_year in rows.all():
        grouped.setdefault(str(symbol), set()).add(int(fiscal_year))
    return {symbol: sorted(values) for symbol, values in grouped.items()}


async def main() -> dict[str, object]:
    output_path = ROOT / 'storage' / 'raw' / 'normalized' / 'coverage' / 'coverage_summary.json'
    output_path.parent.mkdir(parents=True, exist_ok=True)

    session_factory = get_session_factory()
    async with session_factory() as session:
        current_revision = await session.scalar(text('select version_num from alembic_version'))
        companies = list((await session.scalars(select(ListedCompany).order_by(ListedCompany.symbol.asc()))).all())

        counts = {
            'sources': int(await session.scalar(select(func.count()).select_from(SourceRegistry)) or 0),
            'calendar_days': int(await session.scalar(select(func.count()).select_from(MarketCalendar)) or 0),
            'companies': len(companies),
            'aliases': int(await session.scalar(select(func.count()).select_from(CompanyAlias)) or 0),
            'documents': int(await session.scalar(select(func.count()).select_from(SourceDocument)) or 0),
            'prices': int(await session.scalar(select(func.count()).select_from(MarketPriceDaily)) or 0),
            'financial_periods': int(await session.scalar(select(func.count()).select_from(FinancialPeriod)) or 0),
            'financial_statement_lines': int(await session.scalar(select(func.count()).select_from(FinancialStatementLine)) or 0),
            'dividends': int(await session.scalar(select(func.count()).select_from(Dividend)) or 0),
        }

        alias_counts = await _group_counts(session, CompanyAlias, 'company_symbol')
        document_counts = await _group_counts(session, SourceDocument, 'company_symbol')
        price_counts = await _group_counts(session, MarketPriceDaily, 'company_symbol')
        period_counts = await _group_counts(session, FinancialPeriod, 'company_symbol')
        line_counts = await _group_counts(session, FinancialStatementLine, 'company_symbol')
        dividend_counts = await _group_counts(session, Dividend, 'company_symbol')
        period_years = await _group_years(session, FinancialPeriod, 'company_symbol', 'fiscal_year')
        dividend_years = await _group_years(session, Dividend, 'company_symbol', 'fiscal_year')

        gap_rows = await session.execute(
            select(IngestionGap.company_symbol, IngestionGap.gap_type, func.count())
            .where(IngestionGap.status == 'open')
            .group_by(IngestionGap.company_symbol, IngestionGap.gap_type)
        )
        gap_map: dict[str, dict[str, int]] = {}
        for symbol, gap_type, count in gap_rows.all():
            key = str(symbol) if symbol is not None else '_global'
            gap_map.setdefault(key, {})[str(gap_type)] = int(count)

        blocker_rows = await session.execute(
            select(IngestionGap.gap_type, func.count())
            .where(IngestionGap.status == 'open')
            .group_by(IngestionGap.gap_type)
        )
        blockers = {str(gap_type): int(count) for gap_type, count in blocker_rows.all()}

    company_total = len(companies)
    coverage = {
        'aliases': _coverage_block(counts['aliases'], len(alias_counts), company_total),
        'documents': _coverage_block(counts['documents'], len(document_counts), company_total),
        'prices': _coverage_block(counts['prices'], len(price_counts), company_total),
        'financial_periods': _coverage_block(counts['financial_periods'], len(period_counts), company_total),
        'financial_statement_lines': _coverage_block(counts['financial_statement_lines'], len(line_counts), company_total),
        'dividends': _coverage_block(counts['dividends'], len(dividend_counts), company_total),
    }

    per_company = []
    for company in companies:
        per_company.append(
            {
                'symbol': company.symbol,
                'company_name': company.company_name,
                'aliases': alias_counts.get(company.symbol, 0),
                'documents': document_counts.get(company.symbol, 0),
                'prices': price_counts.get(company.symbol, 0),
                'financial_periods': period_counts.get(company.symbol, 0),
                'financial_statement_lines': line_counts.get(company.symbol, 0),
                'dividends': dividend_counts.get(company.symbol, 0),
                'financial_years': period_years.get(company.symbol, []),
                'dividend_years': dividend_years.get(company.symbol, []),
                'open_gaps': gap_map.get(company.symbol, {}),
            }
        )

    summary = {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'alembic_revision': current_revision,
        'counts': counts,
        'coverage': coverage,
        'blockers': blockers,
        'per_company': per_company,
    }

    output_path.write_text(json.dumps(summary, ensure_ascii=True, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return summary


if __name__ == '__main__':
    asyncio.run(main())
