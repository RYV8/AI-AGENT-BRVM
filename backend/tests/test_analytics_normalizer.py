from __future__ import annotations

from app.analytics.normalizer import build_financial_inputs, compute_coverage, normalize_line_items


def test_normalize_line_items_maps_ohada_keys() -> None:
    normalized = normalize_line_items(
        {
            "chiffre_affaires": 1000,
            "resultat_net": 120,
            "capitaux_propres": 500,
            "dettes_financieres": 220,
        }
    )

    assert normalized["revenue"] == 1000
    assert normalized["net_income"] == 120
    assert normalized["equity"] == 500
    assert normalized["debt"] == 220


def test_compute_coverage() -> None:
    coverage = compute_coverage({"revenue": 1, "net_income": 1}, ["revenue", "net_income", "equity"])
    assert coverage == 2 / 3


def test_build_financial_inputs_from_normalized_lines() -> None:
    current = {
        "revenue": 1000,
        "net_income": 110,
        "equity": 420,
        "debt": 150,
        "operating_income": 180,
        "interest_expense": 20,
        "operating_cash_flow": 130,
    }
    previous = {
        "revenue": 950,
        "net_income": 100,
    }

    metrics = build_financial_inputs(current, previous)

    assert metrics.profit_margin is not None
    assert metrics.return_on_equity is not None
    assert metrics.debt_to_equity is not None
    assert metrics.interest_coverage is not None
    assert metrics.stability_score is not None
