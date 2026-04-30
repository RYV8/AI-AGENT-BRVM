from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class GapRecorder:
    def __init__(self, gap_file_path: str | Path) -> None:
        self.gap_file_path = Path(gap_file_path)
        self.gap_file_path.parent.mkdir(parents=True, exist_ok=True)

    def record(
        self,
        *,
        source_domain: str,
        gap_type: str,
        details: str,
        company_symbol: str | None = None,
        gap_year: int | None = None,
        reference_url: str | None = None,
        status: str = "open",
    ) -> dict[str, Any]:
        payload = {
            "recorded_at": datetime.now(timezone.utc).isoformat(),
            "source_domain": source_domain,
            "gap_type": gap_type,
            "details": details,
            "company_symbol": company_symbol,
            "gap_year": gap_year,
            "reference_url": reference_url,
            "status": status,
        }
        with self.gap_file_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=True) + "\n")
        return payload


def build_gap_report(gap_file_path: str | Path, output_path: str | Path) -> dict[str, Any]:
    source = Path(gap_file_path)
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)

    grouped: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "company_symbol": None,
            "gap_year": None,
            "total": 0,
            "sources": {},
            "types": {},
            "latest_status": "open",
        }
    )

    if source.exists():
        for line in source.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue

            symbol = row.get("company_symbol") or "UNKNOWN"
            year = row.get("gap_year")
            year_key = str(year) if year is not None else "unknown"
            key = f"{symbol}:{year_key}"

            bucket = grouped[key]
            bucket["company_symbol"] = symbol
            bucket["gap_year"] = year
            bucket["total"] += 1
            bucket["latest_status"] = row.get("status") or bucket["latest_status"]

            source_domain = row.get("source_domain") or "unknown"
            gap_type = row.get("gap_type") or "unknown"
            bucket["sources"][source_domain] = int(bucket["sources"].get(source_domain, 0)) + 1
            bucket["types"][gap_type] = int(bucket["types"].get(gap_type, 0)) + 1

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "groups": sorted(grouped.values(), key=lambda item: (item["company_symbol"], str(item["gap_year"]))),
        "total_groups": len(grouped),
    }
    target.write_text(json.dumps(report, ensure_ascii=True, indent=2), encoding="utf-8")
    return report
