from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app


def test_health_endpoint(monkeypatch):
    monkeypatch.setenv("OPENAI_COMPAT_BASE_URL", "https://example.com/v1")
    monkeypatch.setenv("OPENAI_COMPAT_API_KEY", "sk-test")

    app = create_app()
    client = TestClient(app)

    response = client.get("/health")
    assert response.status_code == 200

    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["providers"]["openai_compat"] is True
    assert "coding_default" in payload["llm_profiles"]
    assert payload["market"]["timezone"] == "Africa/Abidjan"
