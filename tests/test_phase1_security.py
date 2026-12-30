"""Phase 1 automated smoke and baseline security tests (headers, errors, config)."""

import pytest

from app import create_app


def test_health_endpoint_returns_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data == {"status": "ok", "app": "NavaKart"}


def test_home_endpoint_phase1_bootstrap(client):
    response = client.get("/")
    assert response.status_code == 200
    data = response.get_json()
    assert data["app"] == "NavaKart"
    assert data["phase"] == 1


def test_security_headers_present(client):
    response = client.get("/health")
    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("X-Frame-Options") == "DENY"
    assert response.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    csp = response.headers.get("Content-Security-Policy", "")
    assert "default-src 'self'" in csp
    assert "frame-ancestors 'none'" in csp


def test_html_404_renders_custom_error_page_without_traceback(client):
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    body = response.get_data(as_text=True)
    assert "404" in body
    assert "Not Found" in body
    assert "Traceback" not in body


def test_api_404_returns_structured_json(client):
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    data = response.get_json()
    assert "error" in data
    assert data["error"]["code"] == "NOT_FOUND"
    assert "message" in data["error"]


def test_production_config_rejects_weak_secret_key(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "short")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app("production")


def test_production_config_enforces_secure_cookies_and_hsts(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "a" * 64)
    prod_app = create_app("production")
    assert prod_app.config["DEBUG"] is False
    assert prod_app.config["SESSION_COOKIE_SECURE"] is True
    assert prod_app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert prod_app.config["SESSION_COOKIE_SAMESITE"] == "Lax"
    assert prod_app.config["ENABLE_HSTS"] is True

    with prod_app.test_client() as prod_client:
        response = prod_client.get("/health")
        assert "Strict-Transport-Security" in response.headers


def test_testing_config_keeps_csrf_enabled(app):
    assert app.config["WTF_CSRF_ENABLED"] is True
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"
