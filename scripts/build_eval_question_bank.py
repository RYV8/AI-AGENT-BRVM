#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "storage" / "analytics" / "training" / "qa_traces" / "qa_traces_all.jsonl"
DEFAULT_OUTPUT_DIR = ROOT / "storage" / "analytics" / "evals"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build a balanced BRVM business evaluation question bank")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--limit", type=int, default=80, help="Target number of evaluation questions, normally 50-100")
    parser.add_argument("--min-per-symbol", type=int, default=2)
    return parser.parse_args()


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.exists():
        return rows
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _validated_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [row for row in rows if row.get("validation_status") == "validated"]


def _row_sort_key(row: dict[str, Any]) -> tuple[str, str, int, str]:
    return (
        str(row.get("company_symbol") or ""),
        str(row.get("seed_type") or ""),
        int(row.get("fiscal_year") or 0),
        str(row.get("trace_id") or ""),
    )


def _balanced_select(rows: list[dict[str, Any]], *, limit: int, min_per_symbol: int) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in sorted(rows, key=_row_sort_key):
        grouped[str(row.get("company_symbol") or "UNKNOWN")].append(row)

    selected: list[dict[str, Any]] = []
    selected_ids: set[str] = set()
    symbols = sorted(grouped)

    for symbol in symbols:
        for row in grouped[symbol][: max(0, min_per_symbol)]:
            trace_id = str(row.get("trace_id") or "")
            if trace_id and trace_id not in selected_ids:
                selected.append(row)
                selected_ids.add(trace_id)
            if len(selected) >= limit:
                return selected

    cursor = max(0, min_per_symbol)
    while len(selected) < limit and symbols:
        added = False
        for symbol in symbols:
            rows_for_symbol = grouped[symbol]
            if cursor >= len(rows_for_symbol):
                continue
            row = rows_for_symbol[cursor]
            trace_id = str(row.get("trace_id") or "")
            if trace_id and trace_id not in selected_ids:
                selected.append(row)
                selected_ids.add(trace_id)
                added = True
            if len(selected) >= limit:
                break
        if not added:
            break
        cursor += 1
    return selected


def _to_eval_row(row: dict[str, Any], *, rank: int) -> dict[str, Any]:
    return {
        "eval_id": f"brvm-eval-{rank:04d}",
        "source_trace_id": row.get("trace_id"),
        "company_symbol": row.get("company_symbol"),
        "company_name": row.get("company_name"),
        "category": row.get("seed_type"),
        "fiscal_year": row.get("fiscal_year"),
        "question": row.get("question"),
        "expected_answer": row.get("expected_answer"),
        "expected_answer_candidates": row.get("expected_answer_candidates") or [],
        "expected_citations": row.get("expected_citations") or [],
        "source_domain": row.get("source_domain"),
        "source_document_url": row.get("source_document_url"),
        "source_document_title": row.get("source_document_title"),
        "source_document_date": row.get("source_document_date"),
        "automated_validation_status": row.get("validation_status"),
        "human_validation_status": "pending_human_review",
        "ready_for_regression": True,
    }


def build_eval_bank(rows: list[dict[str, Any]], *, limit: int, min_per_symbol: int) -> list[dict[str, Any]]:
    selected = _balanced_select(_validated_rows(rows), limit=limit, min_per_symbol=min_per_symbol)
    return [_to_eval_row(row, rank=idx) for idx, row in enumerate(selected, start=1)]


def main() -> dict[str, Any]:
    args = parse_args()
    rows = _read_jsonl(args.input)
    eval_rows = build_eval_bank(rows, limit=args.limit, min_per_symbol=args.min_per_symbol)

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    bank_path = output_dir / "brvm_eval_bank.jsonl"
    manifest_path = output_dir / "brvm_eval_manifest.json"
    _write_jsonl(bank_path, eval_rows)

    symbols = sorted({str(row.get("company_symbol")) for row in eval_rows if row.get("company_symbol")})
    categories: dict[str, int] = defaultdict(int)
    for row in eval_rows:
        categories[str(row.get("category") or "unknown")] += 1

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "input": str(args.input),
        "output": str(bank_path),
        "rows_total": len(eval_rows),
        "symbols_total": len(symbols),
        "symbols": symbols,
        "categories": dict(sorted(categories.items())),
        "automated_validated_rows": len([row for row in eval_rows if row.get("automated_validation_status") == "validated"]),
        "human_approved_rows": len([row for row in eval_rows if row.get("human_validation_status") == "approved"]),
        "human_validation_required": True,
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=True, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=True, indent=2))
    return manifest


if __name__ == "__main__":
    main()
