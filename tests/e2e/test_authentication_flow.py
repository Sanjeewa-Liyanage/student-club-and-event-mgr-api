"""End-to-end: a client logs in, calls a protected endpoint and refreshes its token."""

import pytest

from conftest import DEFAULT_PASSWORD

pytestmark = [pytest.mark.django_db, pytest.mark.e2e]


def test_login_access_protected_resource_and_refresh(api_client, user):
    login = api_client.post(
        "/api/v1/auth/token/", {"username": user.username, "password": DEFAULT_PASSWORD}
    )
    assert login.status_code == 200
    tokens = login.json()["data"]

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    me = api_client.get("/api/v1/auth/me/")
    assert me.status_code == 200
    assert me.json()["data"]["username"] == user.username

    api_client.credentials()
    refreshed = api_client.post("/api/v1/auth/token/refresh/", {"refresh": tokens["refresh"]})
    assert refreshed.status_code == 200

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {refreshed.json()['data']['access']}")
    assert api_client.get("/api/v1/auth/me/").status_code == 200


def test_cors_allows_configured_frontend_origin_only(api_client):
    allowed = api_client.options(
        "/api/v1/health/",
        HTTP_ORIGIN="http://localhost:3000",
        HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
    )
    denied = api_client.options(
        "/api/v1/health/",
        HTTP_ORIGIN="https://evil.example.com",
        HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
    )

    assert allowed["Access-Control-Allow-Origin"] == "http://localhost:3000"
    assert "Access-Control-Allow-Origin" not in denied
