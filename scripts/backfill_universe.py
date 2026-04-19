#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.ingestion.backfill import run, run_universe_backfill


if __name__ == "__main__":
    raw_storage = ROOT / "storage" / "raw"
    summary = run(run_universe_backfill(str(raw_storage)))
    print(json.dumps(summary, ensure_ascii=True, indent=2))
