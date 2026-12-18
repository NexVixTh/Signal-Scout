from fastapi.testclient import TestClient
import pytest

from app.auth import validate_auth_settings
from app.config import settings
from app.main import app


def test_required_auth_rejects_missing_or_short_secrets(monkeypatch):
    monkeypatch.setattr(settings, "auth_required", True)
    monkeypatch.setattr(settings, "app_password", "too-short")
    monkeypatch.setattr(settings, "app_session_secret", "also-short")

    with pytest.raises(RuntimeError, match="APP_PASSWORD"):
        validate_auth_settings()


def test_password_gate_protects_workspace_and_api(monkeypatch):
    monkeypatch.setattr(settings, "auth_required", True)
    monkeypatch.setattr(settings, "app_password", "test-password-at-least-16")
    monkeypatch.setattr(settings, "app_session_secret", "test-session-secret-with-at-least-32-characters")
    monkeypatch.setattr(settings, "session_cookie_secure", False)

    with TestClient(app) as client:
        page = client.get("/", follow_redirects=False)
        assert page.status_code == 303
        assert page.headers["location"] == "/login"
        assert client.get("/api/startups").status_code == 401
        assert client.get("/health").json() == {"status": "ok"}

        rejected = client.post("/login", data={"password": "wrong-password"})
        assert rejected.status_code == 401

        accepted = client.post(
            "/login",
            data={"password": "test-password-at-least-16"},
            follow_redirects=False,
        )
        assert accepted.status_code == 303
        assert accepted.headers["location"] == "/"
        assert "httponly" in accepted.headers["set-cookie"].lower()
        assert "samesite=strict" in accepted.headers["set-cookie"].lower()
        assert client.get("/api/startups").status_code == 200

        logged_out = client.post("/logout", follow_redirects=False)
        assert logged_out.status_code == 303
        assert client.get("/api/startups").status_code == 401


def test_password_gate_rejects_cross_origin_mutations(monkeypatch):
    monkeypatch.setattr(settings, "auth_required", True)
    monkeypatch.setattr(settings, "app_password", "test-password-at-least-16")
    monkeypatch.setattr(settings, "app_session_secret", "test-session-secret-with-at-least-32-characters")
    monkeypatch.setattr(settings, "session_cookie_secure", False)

    with TestClient(app) as client:
        client.post("/login", data={"password": "test-password-at-least-16"})
        response = client.post(
            "/api/startups",
            headers={"origin": "https://attacker.example"},
            json={"name": "Cross-site"},
        )
        assert response.status_code == 403
