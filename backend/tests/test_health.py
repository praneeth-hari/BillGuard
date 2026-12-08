"""Tests for the health check endpoint."""

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

client = TestClient(app)


def test_health_returns_ok() -> None:
    """GET /health should return 200 with status ok."""
    response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "reference_data" in data


@pytest.mark.parametrize("method", ["GET", "HEAD"])
def test_root_redirects_to_web_app(monkeypatch: pytest.MonkeyPatch, method: str) -> None:
    """Opening the API address should send the visitor to the web app."""
    monkeypatch.setattr(settings, "CORS_ORIGINS", ["https://web.example.test"])

    response = client.request(method, "/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "https://web.example.test"


@pytest.mark.parametrize("origins", [[], ["*"]])
def test_root_without_web_url_names_the_service(
    monkeypatch: pytest.MonkeyPatch, origins: list[str]
) -> None:
    """With no usable web address, the root says what this service is."""
    monkeypatch.setattr(settings, "CORS_ORIGINS", origins)

    response = client.get("/", follow_redirects=False)

    assert response.status_code == 200
    assert response.json() == {"service": "BillGuard API", "health": "/health"}
