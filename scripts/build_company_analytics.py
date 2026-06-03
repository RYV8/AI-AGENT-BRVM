#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / 'backend'
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.analytics.pipeline import build_analysis_input_from_records
from app.analytics.service import AnalyticsService
from app.db.models import ListedCompany, Dividend, FinancialStatementLine, MarketPriceDaily
from app.db.session import get_session_factory


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Build daily_factors and company_snapshots directly from BRVM database records')
    parser.add_argument('--symbols', type=str, default='', help='Optional comma-separated company symbols')
    parser.add_argument('--as-of-date', type=str, default='', help='Optional ISO date override')
    parser.add_argument('--dry-run', action='store_true', help='Compute payloads without persisting analytics rows')
    return parser.parse_args()


def _parse_symbols(raw_value: str) -> list[str]:
    return [item.strip().upper() for item in raw_value.split(',') if item.strip()]


async def main() -> dict[str, object]:
    args = parse_args()
    symbols = _parse_symbols(args.symbols)
    as_of_date = date.fromisoformat(args.as_of_date) if args.as_of_date else date.today()

    session_factory = get_session_factory()
    analytics_service = AnalyticsService()

    async with session_factory() as session:
        company_query = select(ListedCompany).order_by(ListedCompany.symbol.asc())
        if symbols:
            company_query = company_query.where(ListedCompany.symbol.in_(symbols))
        companies = list((await session.scalars(company_query)).all())

    selected_symbols = [company.symbol for company in companies]
    recommendation_counts: Counter[str] = Counter()
    previews: list[dict[str, object]] = []
    persisted = 0

    for company in companies:
        async with session_factory() as session:
            statement_rows = list(
                (
                    await session.scalars(
                        select(FinancialStatementLine)
                        .where(FinancialStatementLine.company_symbol == company.symbol)
                        .order_by(FinancialStatementLine.fiscal_year.asc())
                    )
                ).all()
            )
            dividend_rows = list(
                (
                    await session.scalars(
                        select(Dividend)
                        .where(Dividend.company_symbol == company.symbol)
                        .order_by(Dividend.fiscal_year.asc())
                    )
                ).all()
            )
            price_rows = list(
                (
                    await session.scalars(
                        select(MarketPriceDaily)
                        .where(MarketPriceDaily.company_symbol == company.symbol, MarketPriceDaily.trade_date <= as_of_date)
                        .order_by(MarketPriceDaily.trade_date.asc())
                    )
                ).all()
            )

            payload = build_analysis_input_from_records(
                symbol=company.symbol,
                statement_rows=statement_rows,
                dividends=dividend_rows,
                price_rows=price_rows,
                as_of_date=as_of_date,
            )

            if args.dry_run:
                result = analytics_service.engine.evaluate(payload)
            else:
                result, _ = await analytics_service.evaluate_and_persist(
                    session,
                    payload=payload,
                    as_of_date=as_of_date,
                )
                persisted += 1

            recommendation_counts[result.recommendation] += 1
            previews.append(
                {
                    'symbol': company.symbol,
                    'coverage': payload.data_coverage,
                    'recommendation': result.recommendation,
                    'score': result.score,
                    'missing_fields': payload.missing_fields,
                }
            )

    summary = {
        'as_of_date': as_of_date.isoformat(),
        'symbols': selected_symbols,
        'companies_seen': len(selected_symbols),
        'analytics_rows_persisted': persisted,
        'recommendation_counts': dict(sorted(recommendation_counts.items())),
        'preview': previews,
    }
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return summary


if __name__ == '__main__':
    asyncio.run(main())
