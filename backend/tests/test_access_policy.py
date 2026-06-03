from app.auth.access_policy import (
    AccessRule,
    build_access_denied_detail,
    get_endpoint_access_rule,
    get_page_access_rule,
    has_authenticated_access,
)
from app.auth.service import AuthenticatedUser
from app.db.models import UserPreference, UserProfile


def _auth(*, plan_code: str = "standard", roles: list[str] | None = None) -> AuthenticatedUser:
    profile = UserProfile(
        id="policy-profile",
        supabase_user_id="policy-supabase-user",
        email="policy@example.com",
        full_name="Policy User",
        is_active=True,
    )
    preferences = UserPreference(id="policy-preferences", user_profile_id=profile.id)
    return AuthenticatedUser(
        profile=profile,
        roles=roles or (["standard", "pro"] if plan_code == "pro" else ["standard"]),
        plan_code=plan_code,
        preferences=preferences,
    )


def test_public_rules_remain_open_without_session() -> None:
    public_rule = AccessRule(key="public.page", label="Public page")

    assert has_authenticated_access(None, public_rule) is True
    assert has_authenticated_access(None, get_endpoint_access_rule("market.realtime")) is True
    assert has_authenticated_access(None, get_endpoint_access_rule("events.realtime")) is True


def test_authenticated_rules_block_anonymous_users() -> None:
    rule = AccessRule(key="auth.page", label="Private page", auth_required=True)

    assert has_authenticated_access(None, rule) is False
    assert has_authenticated_access(_auth(), rule) is True


def test_plan_based_access_requires_minimum_plan() -> None:
    rule = AccessRule(key="app.compare", label="Comparateur", auth_required=True, minimum_plan="investisseur")

    assert has_authenticated_access(_auth(plan_code="investisseur"), rule) is True
    assert has_authenticated_access(_auth(plan_code="pro"), rule) is True
    assert has_authenticated_access(_auth(plan_code="standard"), rule) is False


def test_admin_bypasses_plan_restriction() -> None:
    rule = AccessRule(key="app.compare", label="Comparateur", auth_required=True, minimum_plan="pro")

    assert has_authenticated_access(_auth(plan_code="standard", roles=["standard", "admin"]), rule) is True


def test_role_rules_require_admin_access() -> None:
    rule = get_page_access_rule("app.admin_academy")

    assert has_authenticated_access(_auth(plan_code="standard"), rule) is False
    assert has_authenticated_access(_auth(plan_code="standard", roles=["standard", "admin"]), rule) is True

    detail = build_access_denied_detail(rule)
    assert detail["error"] == "admin_required"
    assert detail["required_roles"] == ["admin"]


def test_service_secret_rules_do_not_accept_user_sessions() -> None:
    rule = get_endpoint_access_rule("admin_jobs.backfill")

    assert rule.service_secret_required is True
    assert has_authenticated_access(_auth(plan_code="pro"), rule) is False


def test_build_access_denied_detail_for_plan_rule() -> None:
    rule = AccessRule(
        key="whatsapp.send_pack",
        label="WhatsApp send pack",
        auth_required=True,
        minimum_plan="investisseur",
        forbidden_error="whatsapp_plan_upgrade_required",
    )

    detail = build_access_denied_detail(rule)

    assert detail["error"] == "whatsapp_plan_upgrade_required"
    assert detail["minimum_plan"] == "investisseur"
    assert "message" in detail
