import pytest
from django.urls import reverse

HEALTH_URL = reverse("v1:health")


@pytest.mark.django_db
def test_health_check_is_public_and_reports_database(api_client):
    response = api_client.get(HEALTH_URL)

    assert HEALTH_URL == "/api/v1/health/"
    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {"status": "ok", "checks": {"database": "ok"}},
    }


def test_health_check_returns_503_when_database_unavailable(api_client, monkeypatch):
    monkeypatch.setattr("config.health.is_database_available", lambda: False)

    response = api_client.get(HEALTH_URL)

    assert response.status_code == 503
    assert response.json()["data"]["checks"]["database"] == "unavailable"
