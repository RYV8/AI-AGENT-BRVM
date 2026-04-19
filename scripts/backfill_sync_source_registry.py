#!/usr/bin/env python3
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.db.session import get_session_factory
from app.ingestion.repository import sync_source_registry


async def main() -> None:
    factory = get_session_factory()
    async with factory() as session:
        rows = await sync_source_registry(session)
    print(json.dumps({"source_rows_upserted": rows}, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
