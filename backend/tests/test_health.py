from __future__ import annotations

from fastapi.testclient import TestClient

import app.api.routes.health as health_routes
from app.main import create_app


async def _ok_probe(_: object) -> dict[str, object]:
    return {"ok": True}


async def _ok_whatsapp(_: object) -> dict[str, object]:
    return {"ok": True, "provider": "console"}


def test_live_endpoint_is_always_available():
    app = create_app()
    client = TestClient(app)

    response = client.get("/live")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"


def test_ready_endpoint_reports_checks(monkeypatch):
    monkeypatch.setenv("OPENAI_COMPAT_BASE_URL", "https://example.com/v1")
    monkeypatch.setenv("OPENAI_COMPAT_API_KEY", "sk-test")
    monkeypatch.setenv("SUPABASE_URL", "https://project-ref.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon-key")
    monkeypatch.setattr(health_routes, "_probe_database", _ok_probe)
    monkeypatch.setattr(health_routes, "_probe_redis", _ok_probe)
    monkeypatch.setattr(health_routes, "_probe_supabase_auth", _ok_probe)
    monkeypatch.setattr(health_routes, "_probe_whatsapp_provider", _ok_whatsapp)

    app = create_app()
    client = TestClient(app)

    response = client.get("/ready")
    assert response.status_code == 200

    payload = response.json()
    assert payload["status"] == "ready"
    assert payload["providers"]["openai_compat"] is True
    assert payload["checks"]["database"]["ok"] is True
    assert payload["checks"]["redis"]["ok"] is True
    assert payload["checks"]["supabase_auth"]["ok"] is True
    assert "coding_default" in payload["llm_profiles"]
    assert payload["market"]["timezone"] == "Africa/Abidjan"


def test_ready_endpoint_skips_supabase_when_unconfigured_locally(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_ANON_KEY", raising=False)
    monkeypatch.setattr(health_routes, "_probe_database", _ok_probe)
    monkeypatch.setattr(health_routes, "_probe_redis", _ok_probe)
    monkeypatch.setattr(health_routes, "_probe_whatsapp_provider", _ok_whatsapp)

    app = create_app()
    client = TestClient(app)

    response = client.get("/ready")
    assert response.status_code == 200

    payload = response.json()
    assert payload["status"] == "ready"
    assert payload["checks"]["supabase_auth"]["ok"] is True
    assert payload["checks"]["supabase_auth"]["skipped"] is True


def test_health_alias_returns_503_when_dependency_fails(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://project-ref.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon-key")
    monkeypatch.setattr(health_routes, "_probe_database", _ok_probe)
    monkeypatch.setattr(health_routes, "_probe_redis", _ok_probe)
    monkeypatch.setattr(health_routes, "_probe_whatsapp_provider", _ok_whatsapp)

    async def _supabase_failure(_: object) -> dict[str, object]:
        return {"ok": False, "detail": "upstream unavailable"}

    monkeypatch.setattr(health_routes, "_probe_supabase_auth", _supabase_failure)

    app = create_app()
    client = TestClient(app)

    response = client.get("/health")
    assert response.status_code == 503
    payload = response.json()
    assert payload["status"] == "not_ready"
    assert payload["checks"]["supabase_auth"]["ok"] is False
