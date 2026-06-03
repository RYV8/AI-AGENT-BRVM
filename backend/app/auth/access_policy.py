from __future__ import annotations

from dataclasses import dataclass

from app.auth.service import AuthenticatedUser

PLAN_ORDER = {
    "standard": 0,
    "investisseur": 1,
    "pro": 2,
}

PLAN_LABELS = {
    "standard": "Decouverte",
    "investisseur": "Investisseur",
    "pro": "Pro",
}


@dataclass(frozen=True, slots=True)
class AccessRule:
    key: str
    label: str
    auth_required: bool = False
    minimum_plan: str | None = None
    required_roles: tuple[str, ...] = ()
    service_secret_required: bool = False
    forbidden_error: str | None = None
    forbidden_message: str | None = None


PAGE_ACCESS_RULES: dict[str, AccessRule] = {
    "app.console": AccessRule(key="app.console", label="Console agent", auth_required=True),
    "app.companies": AccessRule(key="app.companies", label="Entreprises", auth_required=True),
    "app.company_detail": AccessRule(key="app.company_detail", label="Fiche entreprise", auth_required=True),
    "app.compare": AccessRule(
        key="app.compare",
        label="Comparateur",
        auth_required=True,
        minimum_plan="investisseur",
        forbidden_message="Le comparateur est disponible a partir du plan Investisseur.",
    ),
    "app.content_pack": AccessRule(
        key="app.content_pack",
        label="Pack contenu",
        auth_required=True,
        minimum_plan="investisseur",
        forbidden_message="Le pack contenu audio, video et WhatsApp est disponible a partir du plan Investisseur.",
    ),
    "app.academy": AccessRule(key="app.academy", label="Academie", auth_required=True),
    "app.academy_course": AccessRule(key="app.academy_course", label="Cours academie", auth_required=True),
    "app.academy_lesson": AccessRule(key="app.academy_lesson", label="Lecon academie", auth_required=True),
    "app.academy_support": AccessRule(key="app.academy_support", label="Support academie", auth_required=True),
    "app.settings": AccessRule(key="app.settings", label="Parametres", auth_required=True),
    "app.admin_academy": AccessRule(
        key="app.admin_academy",
        label="Administration academie",
        auth_required=True,
        required_roles=("admin",),
    ),
    "app.access_denied": AccessRule(key="app.access_denied", label="Acces refuse", auth_required=True),
}


ENDPOINT_ACCESS_RULES: dict[str, AccessRule] = {
    "app.top_companies": AccessRule(key="app.top_companies", label="Top companies"),
    "app.company_profile": AccessRule(key="app.company_profile", label="Company profile", auth_required=True),
    "app.compare_companies": AccessRule(
        key="app.compare_companies",
        label="Company compare",
        auth_required=True,
        minimum_plan="investisseur",
        forbidden_message="Le comparateur est disponible a partir du plan Investisseur.",
    ),
    "academy.tracks": AccessRule(key="academy.tracks", label="Academy tracks"),
    "academy.dashboard": AccessRule(key="academy.dashboard", label="Academy dashboard", auth_required=True),
    "academy.course_detail": AccessRule(key="academy.course_detail", label="Academy course", auth_required=True),
    "academy.lesson_detail": AccessRule(key="academy.lesson_detail", label="Academy lesson", auth_required=True),
    "academy.lesson_progress": AccessRule(key="academy.lesson_progress", label="Academy lesson progress", auth_required=True),
    "academy.course_progress": AccessRule(key="academy.course_progress", label="Academy course progress", auth_required=True),
    "academy.admin": AccessRule(
        key="academy.admin",
        label="Academy admin",
        auth_required=True,
        required_roles=("admin",),
    ),
    "analysis.latest": AccessRule(key="analysis.latest", label="Latest analysis", auth_required=True),
    "analysis.list": AccessRule(key="analysis.list", label="Analysis list", auth_required=True),
    "analysis.run": AccessRule(key="analysis.run", label="Run analysis", auth_required=True),
    "analysis.detail": AccessRule(key="analysis.detail", label="Analysis detail", auth_required=True),
    "analysis.chat": AccessRule(key="analysis.chat", label="Grounded chat", auth_required=True),
    "analysis.research_web": AccessRule(key="analysis.research_web", label="Research web", auth_required=True),
    "market.realtime": AccessRule(key="market.realtime", label="Realtime market"),
    "events.realtime": AccessRule(key="events.realtime", label="Realtime events"),
    "internal_knowledge.search": AccessRule(
        key="internal_knowledge.search",
        label="Internal knowledge search",
        auth_required=True,
    ),
    "whatsapp.overview": AccessRule(key="whatsapp.overview", label="WhatsApp overview", auth_required=True),
    "whatsapp.verification_start": AccessRule(
        key="whatsapp.verification_start",
        label="WhatsApp verification start",
        auth_required=True,
        minimum_plan="investisseur",
        forbidden_error="whatsapp_plan_upgrade_required",
        forbidden_message="WhatsApp est disponible a partir du plan Investisseur.",
    ),
    "whatsapp.verification_confirm": AccessRule(
        key="whatsapp.verification_confirm",
        label="WhatsApp verification confirm",
        auth_required=True,
        minimum_plan="investisseur",
        forbidden_error="whatsapp_plan_upgrade_required",
        forbidden_message="WhatsApp est disponible a partir du plan Investisseur.",
    ),
    "whatsapp.unlink": AccessRule(
        key="whatsapp.unlink",
        label="WhatsApp unlink",
        auth_required=True,
        minimum_plan="investisseur",
        forbidden_error="whatsapp_plan_upgrade_required",
        forbidden_message="WhatsApp est disponible a partir du plan Investisseur.",
    ),
    "whatsapp.send_pack": AccessRule(
        key="whatsapp.send_pack",
        label="WhatsApp send pack",
        auth_required=True,
        minimum_plan="investisseur",
        forbidden_error="whatsapp_plan_upgrade_required",
        forbidden_message="WhatsApp est disponible a partir du plan Investisseur.",
    ),
    "billing.status": AccessRule(key="billing.status", label="Billing status", auth_required=True),
    "billing.checkout": AccessRule(key="billing.checkout", label="Billing checkout", auth_required=True),
    "billing.subscription.cancel": AccessRule(
        key="billing.subscription.cancel",
        label="Billing subscription cancel",
        auth_required=True,
    ),
    "billing.subscription.reactivate": AccessRule(
        key="billing.subscription.reactivate",
        label="Billing subscription reactivate",
        auth_required=True,
    ),
    "admin_jobs.backfill": AccessRule(
        key="admin_jobs.backfill",
        label="Backfill admin job",
        service_secret_required=True,
    ),
    "admin_jobs.reindex": AccessRule(
        key="admin_jobs.reindex",
        label="Reindex admin job",
        service_secret_required=True,
    ),
    "admin_observability.summary": AccessRule(
        key="admin_observability.summary",
        label="Observability summary",
        service_secret_required=True,
    ),
}


def normalize_plan_code(value: str | None) -> str:
    if not value:
        return "standard"
    normalized = str(value).strip().lower()
    return normalized or "standard"


def get_plan_rank(value: str | None) -> int:
    return PLAN_ORDER.get(normalize_plan_code(value), -1)


def has_minimum_plan(plan_code: str | None, minimum_plan: str) -> bool:
    return get_plan_rank(plan_code) >= get_plan_rank(minimum_plan)


def is_admin_user(auth: AuthenticatedUser | None) -> bool:
    if auth is None:
        return False
    return "admin" in set(auth.roles)


def has_authenticated_access(auth: AuthenticatedUser | None, rule: AccessRule) -> bool:
    if rule.service_secret_required:
        return False
    if not rule.auth_required:
        return True
    if auth is None:
        return False
    if is_admin_user(auth):
        return True
    if rule.required_roles and not set(auth.roles).intersection(rule.required_roles):
        return False
    if rule.minimum_plan and not has_minimum_plan(auth.plan_code, rule.minimum_plan):
        return False
    return True


def build_access_denied_detail(rule: AccessRule) -> dict[str, object]:
    detail: dict[str, object] = {}

    if rule.minimum_plan:
        detail["minimum_plan"] = normalize_plan_code(rule.minimum_plan)
    if rule.required_roles:
        detail["required_roles"] = list(rule.required_roles)

    if rule.forbidden_error:
        detail["error"] = rule.forbidden_error
    elif rule.minimum_plan:
        detail["error"] = "plan_upgrade_required"
    elif rule.required_roles == ("admin",):
        detail["error"] = "admin_required"
    else:
        detail["error"] = "forbidden"

    if rule.forbidden_message:
        detail["message"] = rule.forbidden_message
    elif rule.minimum_plan:
        minimum_plan = normalize_plan_code(rule.minimum_plan)
        detail["message"] = f"Cette fonctionnalite requiert au minimum le plan {PLAN_LABELS.get(minimum_plan, minimum_plan.title())}."
    elif rule.required_roles == ("admin",):
        detail["message"] = "Cette fonctionnalite est reservee aux administrateurs."
    else:
        detail["message"] = "Vous n'avez pas les droits necessaires pour cette fonctionnalite."

    return detail


def get_endpoint_access_rule(resource_key: str) -> AccessRule:
    try:
        return ENDPOINT_ACCESS_RULES[resource_key]
    except KeyError as exc:  # pragma: no cover - defensive guard
        raise KeyError(f"Unknown endpoint access rule: {resource_key}") from exc


def get_page_access_rule(resource_key: str) -> AccessRule:
    try:
        return PAGE_ACCESS_RULES[resource_key]
    except KeyError as exc:  # pragma: no cover - defensive guard
        raise KeyError(f"Unknown page access rule: {resource_key}") from exc
