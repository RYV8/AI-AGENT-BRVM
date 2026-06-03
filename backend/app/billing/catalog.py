from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PlanDefinition:
    code: str
    label: str
    description: str
    price_minor: int
    currency_iso: str = "XOF"
    checkout_enabled: bool = False
    contact_only: bool = False


PLAN_CATALOG: dict[str, PlanDefinition] = {
    "standard": PlanDefinition(
        code="standard",
        label="Decouverte",
        description="Acces gratuit pour demarrer sur BRVM Insight avec 3 analyses offertes a l'inscription.",
        price_minor=0,
        checkout_enabled=False,
    ),
    "investisseur": PlanDefinition(
        code="investisseur",
        label="Investisseur",
        description="Acces payant individuel avec comparateur et pack WhatsApp.",
        price_minor=9900,
        checkout_enabled=True,
    ),
    "pro": PlanDefinition(
        code="pro",
        label="Pro",
        description="Offre entreprise et conseil, activee hors self-service.",
        price_minor=39000,
        checkout_enabled=False,
        contact_only=True,
    ),
}


def normalize_plan_code(value: str | None) -> str:
    if value is None:
        return "standard"
    normalized = str(value).strip().lower()
    return normalized or "standard"


def get_plan_definition(plan_code: str) -> PlanDefinition:
    normalized = normalize_plan_code(plan_code)
    try:
        return PLAN_CATALOG[normalized]
    except KeyError as exc:
        raise KeyError(f"Unknown billing plan: {plan_code}") from exc


def is_paid_plan(plan_code: str | None) -> bool:
    definition = get_plan_definition(normalize_plan_code(plan_code))
    return definition.price_minor > 0


def list_plan_definitions() -> list[PlanDefinition]:
    return [PLAN_CATALOG["standard"], PLAN_CATALOG["investisseur"], PLAN_CATALOG["pro"]]
