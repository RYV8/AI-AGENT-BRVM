from __future__ import annotations

import re
from pathlib import Path

from app.auth.access_policy import ENDPOINT_ACCESS_RULES, PAGE_ACCESS_RULES


ROOT = Path(__file__).resolve().parents[2]
FRONTEND_ACCESS_CONTROL = ROOT / "frontend/src/lib/access-control.ts"
ROUTE_FILES = [
    ROOT / "backend/app/api/routes/v1.py",
    ROOT / "backend/app/api/routes/app_v1.py",
    ROOT / "backend/app/api/routes/billing.py",
    ROOT / "backend/app/api/routes/whatsapp.py",
    ROOT / "backend/app/api/routes/academy.py",
    ROOT / "backend/app/api/routes/internal_knowledge.py",
    ROOT / "backend/app/api/routes/observability.py",
]


def _extract_frontend_page_keys() -> set[str]:
    text = FRONTEND_ACCESS_CONTROL.read_text(encoding="utf-8")
    start = text.index("const PAGE_ACCESS_RULES:")
    end = text.index("};", start)
    block = text[start:end]
    return set(re.findall(r'^\s{2}"([^"]+)":\s*\{', block, flags=re.MULTILINE))


def _extract_backend_endpoint_keys() -> set[str]:
    pattern = re.compile(r'require_endpoint_access\(\s*(?:"([^"]+)"|\'([^\']+)\')\s*\)')
    keys: set[str] = set()
    for path in ROUTE_FILES:
        text = path.read_text(encoding="utf-8")
        for double_quoted, single_quoted in pattern.findall(text):
            keys.add(double_quoted or single_quoted)
    return keys


def test_page_access_matrix_matches_frontend_contract() -> None:
    assert _extract_frontend_page_keys() == set(PAGE_ACCESS_RULES)


def test_backend_endpoint_access_matrix_matches_route_usage() -> None:
    assert _extract_backend_endpoint_keys() == set(ENDPOINT_ACCESS_RULES)


def test_free_analysis_quota_is_still_explicit() -> None:
    standard = PAGE_ACCESS_RULES["app.console"]
    compare = PAGE_ACCESS_RULES["app.compare"]

    assert standard.auth_required is True
    assert compare.minimum_plan == "investisseur"
    assert "Investisseur" in (compare.forbidden_message or "")

