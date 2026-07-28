#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
import json
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlsplit, urlunsplit

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.core.config import Settings

COVERAGE_SCRIPT = ROOT / "scripts" / "report_data_coverage.py"
QA_SCRIPT = ROOT / "scripts" / "run_qa_regression.py"
DATASET_SCRIPT = ROOT / "scripts" / "build_qa_traces_dataset.py"
INCREMENTAL_SCRIPT = ROOT / "scripts" / "run_incremental_update.py"
QA_MANIFEST = ROOT / "storage" / "analytics" / "training" / "qa_traces" / "manifest.json"
ERROR_TAIL_LIMIT = 4000


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run production data/agent readiness checks")
    parser.add_argument("--embedding-backend", choices=["auto", "hash", "native"], default="native")
    parser.add_argument("--qa-limit", type=int, default=3)
    parser.add_argument("--incremental-symbol", type=str, default="NSBC")
    parser.add_argument("--min-companies", type=int, default=21)
    parser.add_argument("--min-qa-cases", type=int, default=5)
    parser.add_argument("--min-dataset-rows", type=int, default=50)
    parser.add_argument("--max-dataset-review-rows", type=int, default=0)
    parser.add_argument("--skip-qa", action="store_true")
    parser.add_argument("--skip-incremental", action="store_true")
    parser.add_argument("--skip-db-preflight", action="store_true")
    parser.add_argument("--rebuild-dataset", action="store_true")
    parser.add_argument("--retries", type=int, default=1)
    parser.add_argument("--retry-delay-seconds", type=float, default=3.0)
    parser.add_argument("--db-timeout-seconds", type=float, default=10.0)
    return parser.parse_args()


def _tail(value: str, limit: int = ERROR_TAIL_LIMIT) -> str:
    return value.strip()[-limit:]


def _redact_url(raw_url: str | None) -> dict[str, Any]:
    if not raw_url:
        return {"configured": False}
    parsed = urlsplit(raw_url)
    return {
        "configured": True,
        "scheme": parsed.scheme,
        "username": parsed.username,
        "host": parsed.hostname,
        "port": parsed.port,
        "database": parsed.path.lstrip("/") or None,
        "query_keys": sorted(key for key, _ in parse_qsl(parsed.query, keep_blank_values=True)),
    }


def _redact_exception_text(value: str) -> str:
    # Keep provider diagnostics while removing credentials embedded in URLs.
    words = []
    for item in value.split():
        if "://" not in item:
            words.append(item)
            continue
        try:
            parsed = urlsplit(item)
        except ValueError:
            words.append("<redacted-url>")
            continue
        if parsed.password is None:
            words.append(item)
            continue
        netloc = parsed.hostname or ""
        if parsed.username:
            netloc = f"{parsed.username}:***@{netloc}"
        if parsed.port:
            netloc = f"{netloc}:{parsed.port}"
        words.append(urlunsplit((parsed.scheme, netloc, parsed.path, parsed.query, parsed.fragment)))
    return " ".join(words)


def _resolve_host(host: str | None) -> dict[str, Any]:
    if not host:
        return {"ok": False, "detail": "host_missing"}
    try:
        addresses = sorted({item[4][0] for item in socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)})
    except socket.gaierror as exc:
        return {"ok": False, "detail": f"{exc.__class__.__name__}: {exc}"}
    return {"ok": True, "addresses": addresses[:5], "addresses_total": len(addresses)}


def _check_tcp(host: str | None, port: int | None, *, timeout_seconds: float) -> dict[str, Any]:
    if not host or not port:
        return {"ok": False, "detail": "host_or_port_missing"}
    try:
        with socket.create_connection((host, port), timeout=timeout_seconds):
            return {"ok": True}
    except OSError as exc:
        return {"ok": False, "detail": f"{exc.__class__.__name__}: {exc}"}


def _classify_connectivity_error(detail: str) -> str:
    normalized = detail.lower()
    if "tenant/user" in normalized and "not found" in normalized:
        return "supabase_project_or_pooler_tenant_not_found"
    if "name or service not known" in normalized or "temporary failure in name resolution" in normalized:
        return "dns_resolution_failed"
    if "password authentication failed" in normalized:
        return "database_authentication_failed"
    if "timeout" in normalized or "timed out" in normalized:
        return "database_connection_timeout"
    if "connection refused" in normalized:
        return "database_connection_refused"
    return "database_connection_failed"


async def _probe_database_sql(database_url: str, *, timeout_seconds: float) -> dict[str, Any]:
    engine = create_async_engine(database_url, pool_pre_ping=True, connect_args={"timeout": timeout_seconds})
    try:
        async with engine.connect() as connection:
            await asyncio.wait_for(connection.execute(text("SELECT 1")), timeout=timeout_seconds)
        return {"ok": True}
    except Exception as exc:  # pragma: no cover - depends on runtime services
        detail = _redact_exception_text(f"{exc.__class__.__name__}: {exc}")
        return {"ok": False, "classification": _classify_connectivity_error(detail), "detail": detail}
    finally:
        await engine.dispose()


def _check_database_preflight(*, timeout_seconds: float) -> tuple[dict[str, Any], dict[str, Any]]:
    settings = Settings(runtime_role="worker")
    database = urlsplit(settings.database_url)
    alembic = urlsplit(settings.alembic_database_url or "")
    supabase = urlsplit(settings.supabase_url or "")

    data: dict[str, Any] = {
        "database_url": _redact_url(settings.database_url),
        "alembic_database_url": _redact_url(settings.alembic_database_url),
        "supabase_url": _redact_url(settings.supabase_url),
        "database_host_dns": _resolve_host(database.hostname),
        "alembic_host_dns": _resolve_host(alembic.hostname),
        "supabase_host_dns": _resolve_host(supabase.hostname),
        "database_tcp": _check_tcp(database.hostname, database.port, timeout_seconds=timeout_seconds),
    }
    data["database_sql"] = asyncio.run(_probe_database_sql(settings.database_url, timeout_seconds=timeout_seconds))
    data["ok"] = bool(data["database_sql"].get("ok"))

    metadata = {"timeout_seconds": timeout_seconds, "returncode": 0 if data["ok"] else 1}
    return data, metadata


def _parse_json_output(output: str) -> dict[str, Any] | None:
    stripped = output.strip()
    if not stripped:
        return None
    try:
        parsed = json.loads(stripped)
    except json.JSONDecodeError:
        parsed = None
    if isinstance(parsed, dict):
        return parsed

    lines = stripped.splitlines()
    for idx in range(len(lines) - 1, -1, -1):
        if not lines[idx].lstrip().startswith("{"):
            continue
        candidate = "\n".join(lines[idx:])
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            return parsed
    return None


def _run_json_command(
    command: list[str],
    *,
    retries: int = 0,
    retry_delay_seconds: float = 0.0,
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    attempts: list[dict[str, Any]] = []
    parsed: dict[str, Any] | None = None
    completed: subprocess.CompletedProcess[str] | None = None
    total_attempts = max(0, retries) + 1
    for attempt in range(1, total_attempts + 1):
        completed = subprocess.run(command, check=False, capture_output=True, text=True)
        parsed = _parse_json_output(completed.stdout)
        attempts.append(
            {
                "attempt": attempt,
                "returncode": completed.returncode,
                "parsed_json": parsed is not None,
                "stderr_tail": _tail(completed.stderr),
            }
        )
        if completed.returncode == 0 and parsed is not None:
            break
        if attempt < total_attempts and retry_delay_seconds > 0:
            time.sleep(retry_delay_seconds)

    assert completed is not None
    metadata = {
        "command": command,
        "returncode": completed.returncode,
        "attempts": attempts,
        "stdout_tail": _tail(completed.stdout),
        "stderr": _tail(completed.stderr),
        "stderr_tail": _tail(completed.stderr),
    }
    return parsed, metadata


def _check_coverage(summary: dict[str, Any], *, min_companies: int) -> tuple[bool, list[str]]:
    failures: list[str] = []
    counts = summary.get("counts") if isinstance(summary.get("counts"), dict) else {}
    if int(counts.get("companies") or 0) < min_companies:
        failures.append(f"companies_below_min:{counts.get('companies')}")

    blockers = summary.get("blockers") if isinstance(summary.get("blockers"), dict) else {}
    if blockers:
        failures.append("open_ingestion_gaps")

    coverage = summary.get("coverage") if isinstance(summary.get("coverage"), dict) else {}
    for key in (
        "aliases",
        "documents",
        "prices",
        "financial_periods",
        "financial_statement_lines",
        "dividends",
    ):
        block = coverage.get(key) if isinstance(coverage.get(key), dict) else {}
        if float(block.get("company_coverage_ratio") or 0.0) < 1.0:
            failures.append(f"coverage_incomplete:{key}")
    return not failures, failures


def _check_qa(summary: dict[str, Any], *, min_cases: int) -> tuple[bool, list[str]]:
    failures: list[str] = []
    if int(summary.get("cases_total") or 0) < min_cases:
        failures.append(f"qa_cases_below_min:{summary.get('cases_total')}")
    if int(summary.get("cases_failed") or 0) > 0:
        failures.append(f"qa_cases_failed:{summary.get('cases_failed')}")
    return not failures, failures


def _check_dataset(summary: dict[str, Any], *, min_rows: int, max_review_rows: int) -> tuple[bool, list[str]]:
    failures: list[str] = []
    if int(summary.get("rows_total") or 0) < min_rows:
        failures.append(f"dataset_rows_below_min:{summary.get('rows_total')}")
    if int(summary.get("rows_needs_review") or 0) > max_review_rows:
        failures.append(f"dataset_review_rows:{summary.get('rows_needs_review')}")
    if float(summary.get("validation_rate") or 0.0) < 1.0:
        failures.append(f"dataset_validation_rate:{summary.get('validation_rate')}")
    return not failures, failures


def _check_incremental(summary: dict[str, Any]) -> tuple[bool, list[str]]:
    failures: list[str] = []
    if summary.get("ok") is False:
        failures.append("incremental_pipeline_failed")
    steps = summary.get("steps") if isinstance(summary.get("steps"), dict) else {}
    documents = steps.get("documents") if isinstance(steps.get("documents"), dict) else {}
    materialize = documents.get("materialize") if isinstance(documents.get("materialize"), dict) else {}
    index = documents.get("index") if isinstance(documents.get("index"), dict) else {}
    analytics = steps.get("analytics") if isinstance(steps.get("analytics"), dict) else {}

    if documents.get("ok") is False:
        failures.append("incremental_documents_failed")
    if materialize.get("ok") is False or int(materialize.get("returncode") or 0) != 0:
        failures.append("incremental_materialize_failed")
    if materialize.get("failed"):
        failures.append("incremental_materialize_failed")
    if index.get("ok") is False or int(index.get("returncode") or 0) != 0:
        failures.append("incremental_index_failed")
    if index.get("failed"):
        failures.append("incremental_index_failed")
    if analytics.get("ok") is False or int(analytics.get("returncode") or 0) != 0:
        failures.append("incremental_analytics_failed")
    if int(analytics.get("companies_seen") or 0) < 1:
        failures.append("incremental_analytics_empty")
    return not failures, sorted(set(failures))


def _make_check(name: str, ok: bool, failures: list[str], data: dict[str, Any] | None, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "name": name,
        "ok": ok,
        "failures": failures,
        "data": data,
        "metadata": metadata or {},
    }


def main() -> dict[str, Any]:
    args = parse_args()
    checks: list[dict[str, Any]] = []
    db_available = True

    if not args.skip_db_preflight:
        db_preflight, db_preflight_meta = _check_database_preflight(timeout_seconds=args.db_timeout_seconds)
        db_available = bool(db_preflight.get("ok"))
        failures = [] if db_available else [str(db_preflight.get("database_sql", {}).get("classification") or "database_unavailable")]
        checks.append(_make_check("database_connectivity", db_available, failures, db_preflight, db_preflight_meta))

    if not db_available:
        checks.append(_make_check("coverage", False, ["skipped_db_unavailable"], None, {"skipped": True}))
    else:
        coverage, coverage_meta = _run_json_command(
            [sys.executable, str(COVERAGE_SCRIPT)],
            retries=args.retries,
            retry_delay_seconds=args.retry_delay_seconds,
        )
        if coverage is None:
            checks.append(_make_check("coverage", False, ["coverage_output_not_json"], None, coverage_meta))
        else:
            ok, failures = _check_coverage(coverage, min_companies=args.min_companies)
            checks.append(_make_check("coverage", ok, failures, coverage, coverage_meta))

    if not args.skip_qa:
        if not db_available:
            checks.append(_make_check("qa_regression", False, ["skipped_db_unavailable"], None, {"skipped": True}))
        else:
            qa, qa_meta = _run_json_command(
                [
                    sys.executable,
                    str(QA_SCRIPT),
                    "--embedding-backend",
                    args.embedding_backend,
                    "--limit",
                    str(args.qa_limit),
                ],
                retries=args.retries,
                retry_delay_seconds=args.retry_delay_seconds,
            )
            if qa is None:
                checks.append(_make_check("qa_regression", False, ["qa_output_not_json"], None, qa_meta))
            else:
                ok, failures = _check_qa(qa, min_cases=args.min_qa_cases)
                checks.append(_make_check("qa_regression", ok, failures, qa, qa_meta))

    if args.rebuild_dataset:
        dataset, dataset_meta = _run_json_command([sys.executable, str(DATASET_SCRIPT), "--retrieval-limit", str(args.qa_limit)])
    else:
        dataset_meta = {"source": str(QA_MANIFEST), "returncode": 0 if QA_MANIFEST.exists() else 1, "stderr": ""}
        dataset = json.loads(QA_MANIFEST.read_text(encoding="utf-8")) if QA_MANIFEST.exists() else None
    if dataset is None:
        checks.append(_make_check("qa_dataset", False, ["dataset_summary_missing"], None, dataset_meta))
    else:
        ok, failures = _check_dataset(
            dataset,
            min_rows=args.min_dataset_rows,
            max_review_rows=args.max_dataset_review_rows,
        )
        checks.append(_make_check("qa_dataset", ok, failures, dataset, dataset_meta))

    if not args.skip_incremental:
        if not db_available:
            checks.append(_make_check("incremental_dry_run", False, ["skipped_db_unavailable"], None, {"skipped": True}))
        else:
            incremental, incremental_meta = _run_json_command(
                [
                    sys.executable,
                    str(INCREMENTAL_SCRIPT),
                    "--symbols",
                    args.incremental_symbol.upper(),
                    "--updated-after",
                    "2999-01-01T00:00:00+00:00",
                    "--embedding-backend",
                    args.embedding_backend,
                    "--skip-prices",
                    "--skip-financials",
                    "--analytics-dry-run",
                ],
                retries=args.retries,
                retry_delay_seconds=args.retry_delay_seconds,
            )
            if incremental is None:
                checks.append(_make_check("incremental_dry_run", False, ["incremental_output_not_json"], None, incremental_meta))
            else:
                ok, failures = _check_incremental(incremental)
                checks.append(_make_check("incremental_dry_run", ok, failures, incremental, incremental_meta))

    ready = all(check["ok"] for check in checks)
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "ready" if ready else "not_ready",
        "checks_total": len(checks),
        "checks_failed": sum(1 for check in checks if not check["ok"]),
        "checks": checks,
    }
    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return summary


if __name__ == "__main__":
    result = main()
    raise SystemExit(0 if result["status"] == "ready" else 1)
