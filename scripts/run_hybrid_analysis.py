#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import date
from pathlib import Path

from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / 'backend'
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.analytics.pipeline import build_analysis_input_from_records
from app.db.models import Dividend, FinancialStatementLine, MarketPriceDaily
from app.db.session import get_session_factory
from app.orchestrator.service import AnalysisOrchestrator
from app.orchestrator.types import AnalysisMode


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Run a hybrid BRVM analysis from SQL fundamentals + RAG citations')
    parser.add_argument('--symbol', required=True, help='Company symbol')
    parser.add_argument('--mode', default='analysis_standard', help='Analysis mode enum value')
    parser.add_argument('--as-of-date', type=str, default='', help='Optional ISO date override')
    parser.add_argument('--second-opinion', action='store_true', help='Enable second opinion for premium/standard modes')
    return parser.parse_args()


async def main() -> dict[str, object]:
    args = parse_args()
    symbol = args.symbol.strip().upper()
    mode = AnalysisMode(args.mode)
    as_of_date = date.fromisoformat(args.as_of_date) if args.as_of_date else date.today()

    session_factory = get_session_factory()
    orchestrator = AnalysisOrchestrator()

    async with session_factory() as session:
        statement_rows = list(
            (
                await session.scalars(
                    select(FinancialStatementLine)
                    .where(FinancialStatementLine.company_symbol == symbol)
                    .order_by(FinancialStatementLine.fiscal_year.asc())
                )
            ).all()
        )
        dividend_rows = list(
            (
                await session.scalars(
                    select(Dividend)
                    .where(Dividend.company_symbol == symbol)
                    .order_by(Dividend.fiscal_year.asc())
                )
            ).all()
        )
        price_rows = list(
            (
                await session.scalars(
                    select(MarketPriceDaily)
                    .where(MarketPriceDaily.company_symbol == symbol, MarketPriceDaily.trade_date <= as_of_date)
                    .order_by(MarketPriceDaily.trade_date.asc())
                )
            ).all()
        )

        payload = build_analysis_input_from_records(
            symbol=symbol,
            statement_rows=statement_rows,
            dividends=dividend_rows,
            price_rows=price_rows,
            as_of_date=as_of_date,
        )

        result = await orchestrator.run_analysis(
            session=session,
            mode=mode,
            payload=payload,
            second_opinion=args.second_opinion,
        )

    summary = {
        'analysis_id': result.analysis_id,
        'status': result.status,
        'symbol': symbol,
        'mode': mode.value,
        'recommendation': result.report.recommendation,
        'score_global': result.report.score_global,
        'confidence': result.report.confidence,
        'citations': len(result.report.citations),
    }
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return summary


if __name__ == '__main__':
    asyncio.run(main())
