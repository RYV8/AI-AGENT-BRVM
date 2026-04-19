#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.ingestion.backfill import MVP_UNIVERSE_FALLBACK, run, run_document_backfill


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Backfill BRVM documents by company and year")
    parser.add_argument(
        "--symbols",
        type=str,
        default=",".join(entry.symbol for entry in MVP_UNIVERSE_FALLBACK[:15]),
        help="Comma-separated symbols",
    )
    parser.add_argument(
        "--years",
        type=str,
        default=",".join(str(year) for year in range(date.today().year - 10, date.today().year + 1)),
        help="Comma-separated years",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    symbols = [item.strip().upper() for item in args.symbols.split(",") if item.strip()]
    years = [int(item.strip()) for item in args.years.split(",") if item.strip()]

    raw_storage = ROOT / "storage" / "raw"
    summary = run(run_document_backfill(str(raw_storage), symbols=symbols, years=years))
    print(json.dumps(summary, ensure_ascii=True, indent=2))
