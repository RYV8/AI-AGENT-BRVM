#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.ingestion.backfill import MVP_UNIVERSE_FALLBACK, run, run_price_backfill_10y


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Backfill 10-year BRVM daily prices")
    parser.add_argument(
        "--symbols",
        type=str,
        default=",".join(entry.symbol for entry in MVP_UNIVERSE_FALLBACK),
        help="Comma-separated symbols",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    symbols = [item.strip().upper() for item in args.symbols.split(",") if item.strip()]
    raw_storage = ROOT / "storage" / "raw"
    summary = run(run_price_backfill_10y(str(raw_storage), symbols=symbols))
    print(json.dumps(summary, ensure_ascii=True, indent=2))
