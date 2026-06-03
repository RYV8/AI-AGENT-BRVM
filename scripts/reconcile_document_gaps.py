#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import re
import sys
from pathlib import Path

from sqlalchemy import func, select, update

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / 'backend'
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.db.models import FinancialPeriod, IngestionGap, SourceDocument
from app.db.session import get_session_factory

YEAR_PATTERN = re.compile(r'(?:19|20)\d{2}')


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description='Resolve open document_missing gaps when matching documents already exist for the same company/year'
    )
    parser.add_argument('--symbols', type=str, default='', help='Optional comma-separated company symbols')
    parser.add_argument('--dry-run', action='store_true', help='Inspect without updating the database')
    return parser.parse_args()


def _document_candidate_years(document: SourceDocument) -> set[int]:
    years: set[int] = set()
    if document.document_date is not None:
        years.add(document.document_date.year)
    for value in (document.title, document.document_url, document.discovered_from_url):
        if value:
            years.update(int(token) for token in YEAR_PATTERN.findall(value))
    return years


async def main() -> dict[str, object]:
    args = parse_args()
    symbols = [item.strip().upper() for item in args.symbols.split(',') if item.strip()]

    session_factory = get_session_factory()
    async with session_factory() as session:
        gap_query = select(IngestionGap).where(
            IngestionGap.status == 'open',
            IngestionGap.gap_type == 'document_missing',
            IngestionGap.gap_year.is_not(None),
            IngestionGap.company_symbol.is_not(None),
        )
        if symbols:
            gap_query = gap_query.where(IngestionGap.company_symbol.in_(symbols))

        gaps = list((await session.scalars(gap_query.order_by(IngestionGap.company_symbol, IngestionGap.gap_year, IngestionGap.id))).all())
        if not gaps:
            summary = {
                'dry_run': args.dry_run,
                'symbols_filter': symbols,
                'open_gaps_seen': 0,
                'gaps_resolved': 0,
                'resolved_ids': [],
            }
            print(summary)
            return summary

        company_symbols = sorted({gap.company_symbol for gap in gaps if gap.company_symbol})
        documents = list(
            (
                await session.scalars(
                    select(SourceDocument).where(SourceDocument.company_symbol.in_(company_symbols))
                )
            ).all()
        )

        years_by_symbol: dict[str, set[int]] = {}
        for document in documents:
            if not document.company_symbol:
                continue
            years_by_symbol.setdefault(document.company_symbol, set()).update(_document_candidate_years(document))

        period_rows = await session.execute(
            select(FinancialPeriod.company_symbol, FinancialPeriod.fiscal_year)
            .where(FinancialPeriod.company_symbol.in_(company_symbols))
            .group_by(FinancialPeriod.company_symbol, FinancialPeriod.fiscal_year)
        )
        for company_symbol, fiscal_year in period_rows.all():
            years_by_symbol.setdefault(str(company_symbol), set()).add(int(fiscal_year))

        resolved_gap_ids: list[str] = []
        resolved_pairs: dict[str, int] = {}
        for gap in gaps:
            if not gap.company_symbol or gap.gap_year is None:
                continue
            if gap.gap_year in years_by_symbol.get(gap.company_symbol, set()):
                resolved_gap_ids.append(gap.id)
                key = f'{gap.company_symbol}:{gap.gap_year}'
                resolved_pairs[key] = resolved_pairs.get(key, 0) + 1

        if resolved_gap_ids and not args.dry_run:
            await session.execute(
                update(IngestionGap)
                .where(IngestionGap.id.in_(resolved_gap_ids))
                .values(status='resolved', resolved_at=func.now())
            )
            await session.commit()

    summary = {
        'dry_run': args.dry_run,
        'symbols_filter': symbols,
        'open_gaps_seen': len(gaps),
        'gaps_resolved': len(resolved_gap_ids),
        'resolved_pairs': dict(sorted(resolved_pairs.items())),
    }
    print(summary)
    return summary


if __name__ == '__main__':
    asyncio.run(main())
