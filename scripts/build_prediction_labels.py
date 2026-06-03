#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import csv
import sys
from pathlib import Path

from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / 'backend'
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.db.models import MarketPriceDaily
from app.db.session import get_session_factory


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Build forward-return labels for future prediction experiments')
    parser.add_argument('--symbols', type=str, default='', help='Optional comma-separated company symbols')
    parser.add_argument(
        '--output',
        type=Path,
        default=ROOT / 'storage' / 'analytics' / 'training' / 'prediction_labels.csv',
        help='Output CSV path',
    )
    return parser.parse_args()


def _parse_symbols(raw_value: str) -> list[str]:
    return [item.strip().upper() for item in raw_value.split(',') if item.strip()]


def _classify_return(value: float | None) -> str | None:
    if value is None:
        return None
    if value >= 0.05:
        return 'up'
    if value <= -0.05:
        return 'down'
    return 'flat'


def _write_symbol_rows(writer: csv.DictWriter, symbol: str, price_rows: list[tuple[object, float]]) -> int:
    closes = [float(close_price) for _, close_price in price_rows]
    written = 0

    for index, (trade_date, close_price) in enumerate(price_rows):
        current_close = closes[index]

        def forward_return(window: int) -> float | None:
            target_index = index + window
            if current_close == 0 or target_index >= len(closes):
                return None
            return round((closes[target_index] / current_close) - 1.0, 6)

        fwd5 = forward_return(5)
        fwd20 = forward_return(20)
        fwd60 = forward_return(60)
        writer.writerow(
            {
                'company_symbol': symbol,
                'trade_date': trade_date.isoformat(),
                'close_price': round(current_close, 6),
                'forward_return_5d': fwd5,
                'forward_return_20d': fwd20,
                'forward_return_60d': fwd60,
                'label_5d': _classify_return(fwd5),
                'label_20d': _classify_return(fwd20),
                'label_60d': _classify_return(fwd60),
            }
        )
        written += 1

    return written


async def main() -> dict[str, object]:
    args = parse_args()
    symbols = _parse_symbols(args.symbols)

    session_factory = get_session_factory()
    async with session_factory() as session:
        symbol_query = select(MarketPriceDaily.company_symbol).distinct().order_by(MarketPriceDaily.company_symbol.asc())
        if symbols:
            symbol_query = symbol_query.where(MarketPriceDaily.company_symbol.in_(symbols))
        selected_symbols = list((await session.scalars(symbol_query)).all())

    args.output.parent.mkdir(parents=True, exist_ok=True)
    written = 0
    with args.output.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                'company_symbol',
                'trade_date',
                'close_price',
                'forward_return_5d',
                'forward_return_20d',
                'forward_return_60d',
                'label_5d',
                'label_20d',
                'label_60d',
            ],
        )
        writer.writeheader()

        query = (
            select(
                MarketPriceDaily.company_symbol,
                MarketPriceDaily.trade_date,
                MarketPriceDaily.close_price,
            )
            .order_by(MarketPriceDaily.company_symbol.asc(), MarketPriceDaily.trade_date.asc())
        )
        if selected_symbols:
            query = query.where(MarketPriceDaily.company_symbol.in_(selected_symbols))

        async with session_factory() as session:
            result = await session.stream(query)
            current_symbol: str | None = None
            symbol_rows: list[tuple[object, float]] = []

            async for symbol, trade_date, close_price in result:
                if current_symbol is None:
                    current_symbol = str(symbol)
                elif symbol != current_symbol:
                    written += _write_symbol_rows(writer, current_symbol, symbol_rows)
                    symbol_rows = []
                    current_symbol = str(symbol)

                symbol_rows.append((trade_date, float(close_price)))

            if current_symbol is not None and symbol_rows:
                written += _write_symbol_rows(writer, current_symbol, symbol_rows)

    summary = {
        'symbols': selected_symbols,
        'rows_written': written,
        'output': str(args.output),
    }
    print(summary)
    return summary


if __name__ == '__main__':
    asyncio.run(main())
