"""Integration tests for root, /health, and /ready operational endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_root_endpoint_returns_service_metadata(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    payload = response.json()
    assert payload["service"] == "CloudDeploy"
    assert payload["environment"] == "test"
    assert payload["git_sha"] == "testsha"
    assert payload["status"] == "running"
    assert payload["health_url"] == "/health"
    assert payload["ready_url"] == "/ready"
    assert "X-Request-ID" in response.headers
    assert "X-Process-Time-Ms" in response.headers


def test_health_endpoint_preserves_request_id(client: TestClient) -> None:
    response = client.get("/health", headers={"X-Request-ID": "req-health-001"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "healthy"
    assert payload["service"] == "CloudDeploy"
    assert payload["uptime_seconds"] >= 0
    assert response.headers["X-Request-ID"] == "req-health-001"


def test_ready_endpoint_reports_database_ready(client: TestClient) -> None:
    response = client.get("/ready")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ready"
    assert payload["database"]["connected"] is True
    assert payload["database"]["backend"] == "sqlite"
    assert payload["database"]["latency_ms"] >= 0
    assert payload["database"]["error"] is None


def test_ready_endpoint_returns_503_when_database_unavailable(
    client: TestClient,
    monkeypatch: object,
) -> None:
    import app.api.health as health_module

    def mock_unhealthy() -> tuple[bool, float, str | None]:
        return False, 12.5, "OperationalError: database unavailable"

    monkeypatch.setattr(health_module, "check_database_health", mock_unhealthy)  # type: ignore[attr-defined]

    response = client.get("/ready")
    assert response.status_code == 503
    payload = response.json()
    assert payload["status"] == "not_ready"
    assert payload["database"]["connected"] is False
    assert payload["database"]["error"] == "OperationalError: database unavailable"
