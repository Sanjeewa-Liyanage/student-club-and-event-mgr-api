"""OpenAPI schema and Swagger UI availability."""

import importlib

import pytest
from django.urls import clear_url_caches

import config.urls

SCHEMA_URL = "/api/v1/schema/"
DOCS_URL = "/api/v1/docs/"


def test_schema_is_public_and_documents_every_endpoint(api_client):
    response = api_client.get(SCHEMA_URL, HTTP_ACCEPT="application/vnd.oai.openapi+json")

    schema = response.json()
    assert response.status_code == 200
    assert schema["openapi"].startswith("3.")
    assert set(schema["paths"]) == {
        "/api/v1/health/",
        "/api/auth/register/",
        "/api/auth/token/",
        "/api/auth/token/refresh/",
        "/api/auth/me/",
        "/api/auth/change-password/",
        "/api/profiles/",
        "/api/profiles/{id}/",
        "/api/users/",
        "/api/users/{user_id}/",
        "/api/v1/profiles/",
        "/api/v1/profiles/{id}/",
        "/api/v1/auth/token/",
        "/api/v1/auth/google/",
        "/api/v1/auth/token/refresh/",
        "/api/v1/auth/me/",
        "/api/v1/auth/change-password/",
        "/api/v1/auth/forgot-password/",
        "/api/v1/auth/reset-password/",
        "/api/v1/auth/verify-otp/",
        "/api/v1/auth/register/",
        "/api/v1/auth/users/",
        "/api/v1/auth/users/{user_id}/",
    }


def test_schema_marks_only_protected_endpoints_as_requiring_jwt(api_client):
    schema = api_client.get(SCHEMA_URL, HTTP_ACCEPT="application/vnd.oai.openapi+json").json()
    paths = schema["paths"]

    assert schema["components"]["securitySchemes"]["jwtAuth"]["scheme"] == "bearer"
    assert paths["/api/v1/auth/me/"]["get"]["security"] == [{"jwtAuth": []}]
    assert "jwtAuth" not in str(paths["/api/v1/auth/token/"]["post"].get("security", []))
    assert "jwtAuth" not in str(paths["/api/v1/auth/register/"]["post"].get("security", []))
    for action in ("forgot-password", "verify-otp", "reset-password"):
        assert "jwtAuth" not in str(paths[f"/api/v1/auth/{action}/"]["post"].get("security", []))
    assert paths["/api/v1/auth/users/"]["get"]["security"] == [{"jwtAuth": []}]
    users = paths["/api/v1/auth/users/"]
    assert "201" in users["post"]["responses"]
    assert {"search", "role", "is_active"} <= {p["name"] for p in users["get"]["parameters"]}


def test_schema_documents_response_envelope(api_client):
    schema = api_client.get(SCHEMA_URL, HTTP_ACCEPT="application/vnd.oai.openapi+json").json()
    components = schema["components"]["schemas"]

    assert set(components["TokenPairEnvelope"]["properties"]) == {"success", "data", "message"}
    assert "error" in components["ErrorEnvelope"]["properties"]


def test_swagger_ui_is_served(api_client):
    response = api_client.get(DOCS_URL)

    assert response.status_code == 200
    assert "swagger-ui" in response.content.decode()


@pytest.mark.django_db
def test_docs_routes_are_absent_when_disabled(client, settings):
    settings.API_DOCS_ENABLED = False
    clear_url_caches()
    importlib.reload(config.urls)
    try:
        assert client.get(SCHEMA_URL).status_code == 404
        assert client.get(DOCS_URL).status_code == 404
    finally:
        settings.API_DOCS_ENABLED = True
        clear_url_caches()
        importlib.reload(config.urls)
