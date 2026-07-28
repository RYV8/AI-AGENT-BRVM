from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "scripts" / "run_ops_readiness_check.py"
SPEC = importlib.util.spec_from_file_location("run_ops_readiness_check", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
run_ops_readiness_check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(run_ops_readiness_check)


def test_parse_json_output_accepts_sql_logs_before_summary() -> None:
    output = 'INFO sqlalchemy.engine.Engine select 1\n{"status": "ready", "checks_failed": 0}'

    assert run_ops_readiness_check._parse_json_output(output) == {"status": "ready", "checks_failed": 0}


def test_check_coverage_rejects_open_gaps_and_incomplete_blocks() -> None:
    summary = {
        "counts": {"companies": 21},
        "blockers": {"document_missing": 1},
        "coverage": {
            "aliases": {"company_coverage_ratio": 1.0},
            "documents": {"company_coverage_ratio": 0.95},
            "prices": {"company_coverage_ratio": 1.0},
            "financial_periods": {"company_coverage_ratio": 1.0},
            "financial_statement_lines": {"company_coverage_ratio": 1.0},
            "dividends": {"company_coverage_ratio": 1.0},
        },
    }

    ok, failures = run_ops_readiness_check._check_coverage(summary, min_companies=21)

    assert ok is False
    assert "open_ingestion_gaps" in failures
    assert "coverage_incomplete:documents" in failures


def test_check_dataset_accepts_clean_manifest() -> None:
    ok, failures = run_ops_readiness_check._check_dataset(
        {"rows_total": 80, "rows_needs_review": 0, "validation_rate": 1.0},
        min_rows=50,
        max_review_rows=0,
    )

    assert ok is True
    assert failures == []


def test_classify_supabase_pooler_tenant_error() -> None:
    classification = run_ops_readiness_check._classify_connectivity_error(
        "asyncpg.exceptions.InternalServerError: (ENOTFOUND) tenant/user postgres.project not found"
    )

    assert classification == "supabase_project_or_pooler_tenant_not_found"


def test_redact_exception_text_masks_url_password() -> None:
    redacted = run_ops_readiness_check._redact_exception_text(
        "failed postgresql://postgres.project:secret@example.supabase.com:5432/postgres?sslmode=require"
    )

    assert "secret" not in redacted
    assert "postgres.project:***@example.supabase.com:5432" in redacted


def test_check_incremental_rejects_structured_document_failure() -> None:
    ok, failures = run_ops_readiness_check._check_incremental(
        {
            "ok": False,
            "steps": {
                "documents": {
                    "ok": False,
                    "materialize": {"ok": False, "returncode": 1},
                    "index": {"ok": False, "returncode": 1},
                },
                "analytics": {"companies_seen": 1},
            },
        }
    )

    assert ok is False
    assert "incremental_pipeline_failed" in failures
    assert "incremental_documents_failed" in failures
    assert "incremental_materialize_failed" in failures
