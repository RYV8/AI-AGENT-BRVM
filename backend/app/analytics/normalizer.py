from __future__ import annotations

from typing import Iterable

from app.analytics.schemas import FinancialInputs

OHADA_SYSCOA_MAP = {
    "chiffre_affaires": "revenue",
    "produits_des_activites_ordinaires": "revenue",
    "resultat_net": "net_income",
    "capitaux_propres": "equity",
    "dettes_financieres": "debt",
    "charge_interets": "interest_expense",
    "ebit": "operating_income",
    "flux_tresorerie_operationnel": "operating_cash_flow",
    "dividendes": "dividends",
}


def normalize_line_items(raw_line_items: dict[str, float]) -> dict[str, float]:
    normalized: dict[str, float] = {}

    for key, value in raw_line_items.items():
        mapped_key = OHADA_SYSCOA_MAP.get(key.strip().lower())
        if not mapped_key:
            continue
        normalized[mapped_key] = normalized.get(mapped_key, 0.0) + float(value)

    return normalized


def compute_coverage(normalized: dict[str, float], required_keys: Iterable[str]) -> float:
    required = list(required_keys)
    if not required:
        return 1.0

    present = sum(1 for key in required if key in normalized)
    return present / len(required)


def build_financial_inputs(
    current_year: dict[str, float],
    previous_year: dict[str, float] | None = None,
) -> FinancialInputs:
    previous_year = previous_year or {}

    revenue = current_year.get("revenue", 0.0)
    net_income = current_year.get("net_income", 0.0)
    equity = current_year.get("equity", 0.0)
    debt = current_year.get("debt", 0.0)
    ebit = current_year.get("operating_income", 0.0)
    interest_expense = abs(current_year.get("interest_expense", 0.0))
    operating_cash_flow = current_year.get("operating_cash_flow", 0.0)

    prev_revenue = previous_year.get("revenue", revenue)
    prev_net_income = previous_year.get("net_income", net_income)

    profit_margin = (net_income / revenue) if revenue else None
    return_on_equity = (net_income / equity) if equity else None
    debt_to_equity = (debt / equity) if equity else None
    interest_coverage = (ebit / interest_expense) if interest_expense else None
    cash_conversion = (operating_cash_flow / net_income) if net_income else None

    stability = None
    if prev_revenue and prev_net_income:
        revenue_delta = abs(revenue - prev_revenue) / abs(prev_revenue)
        income_delta = abs(net_income - prev_net_income) / abs(prev_net_income)
        stability = max(0.0, 1.0 - min(1.0, (revenue_delta + income_delta) / 2))

    return FinancialInputs(
        profit_margin=profit_margin,
        return_on_equity=return_on_equity,
        debt_to_equity=debt_to_equity,
        interest_coverage=interest_coverage,
        cash_conversion=cash_conversion,
        stability_score=stability,
    )
