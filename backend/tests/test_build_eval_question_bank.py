from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "scripts" / "build_eval_question_bank.py"
SPEC = importlib.util.spec_from_file_location("build_eval_question_bank", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
build_eval_question_bank = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build_eval_question_bank)


def _row(symbol: str, trace_id: str, seed_type: str = "dividends") -> dict[str, object]:
    return {
        "trace_id": trace_id,
        "validation_status": "validated",
        "seed_type": seed_type,
        "company_symbol": symbol,
        "company_name": f"Company {symbol}",
        "question": f"Question {trace_id}",
        "expected_answer": "100 XOF",
        "expected_answer_candidates": ["100 XOF"],
        "expected_citations": [{"citation_id": "C1"}],
        "fiscal_year": 2024,
    }


def test_build_eval_bank_keeps_balanced_symbols_and_pending_human_review() -> None:
    rows = [
        _row("AAA", "a1"),
        _row("AAA", "a2"),
        _row("AAA", "a3"),
        _row("BBB", "b1", "financial_statement_lines"),
        _row("BBB", "b2", "financial_statement_lines"),
        {**_row("CCC", "c1"), "validation_status": "needs_review"},
    ]

    bank = build_eval_question_bank.build_eval_bank(rows, limit=4, min_per_symbol=1)

    assert len(bank) == 4
    assert {row["company_symbol"] for row in bank} == {"AAA", "BBB"}
    assert all(row["human_validation_status"] == "pending_human_review" for row in bank)
    assert all(row["ready_for_regression"] is True for row in bank)
