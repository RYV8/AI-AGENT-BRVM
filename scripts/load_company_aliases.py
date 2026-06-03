#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / 'backend'
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.db.models import ListedCompany
from app.db.session import get_session_factory
from app.ingestion.foundational import COMPANY_ALIAS_OVERRIDES, build_company_alias_records
from app.ingestion.repository import upsert_company_aliases


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Generate and load company aliases from the listed universe')
    parser.add_argument('--symbols', type=str, default='', help='Comma-separated symbols to limit the load')
    return parser.parse_args()


async def main() -> dict[str, object]:
    args = parse_args()
    symbols = {item.strip().upper() for item in args.symbols.split(',') if item.strip()}
    output_path = ROOT / 'storage' / 'raw' / 'normalized' / 'aliases' / 'company_aliases.jsonl'
    output_path.parent.mkdir(parents=True, exist_ok=True)

    session_factory = get_session_factory()
    async with session_factory() as session:
        statement = select(ListedCompany).order_by(ListedCompany.symbol.asc())
        rows = list((await session.scalars(statement)).all())
        if symbols:
            rows = [row for row in rows if row.symbol in symbols]

        records = []
        serialized_rows = []
        for company in rows:
            alias_records = build_company_alias_records(
                company.symbol,
                company.company_name,
                company.source_domain,
                extra_aliases=COMPANY_ALIAS_OVERRIDES.get(company.symbol, ()),
                notes='generated_from_listed_companies',
            )
            records.extend(alias_records)
            serialized_rows.extend(
                {
                    'company_symbol': record.company_symbol,
                    'alias_value': record.alias_value,
                    'normalized_value': record.normalized_value,
                    'alias_type': record.alias_type,
                    'source_domain': record.source_domain,
                    'is_active': record.is_active,
                    'notes': record.notes,
                }
                for record in alias_records
            )

        written = await upsert_company_aliases(session, records=records)

    with output_path.open('w', encoding='utf-8') as handle:
        for row in serialized_rows:
            handle.write(json.dumps(row, ensure_ascii=True) + '\n')

    summary = {
        'companies_processed': len(rows),
        'alias_records_prepared': len(serialized_rows),
        'alias_rows_written': written,
        'artifact_path': str(output_path),
    }
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return summary


if __name__ == '__main__':
    asyncio.run(main())
