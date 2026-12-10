import pytest
from django.urls import reverse
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.tokens import RefreshToken

from conftest import DEFAULT_PASSWORD

pytestmark = pytest.mark.django_db

TOKEN_URL = reverse("v1:authentication:token-obtain")
REFRESH_URL = reverse("v1:authentication:token-refresh")
ME_URL = reverse("v1:authentication:current-user")


def test_urls_are_versioned():
    assert TOKEN_URL == "/api/v1/auth/token/"
    assert REFRESH_URL == "/api/v1/auth/token/refresh/"
    assert ME_URL == "/api/v1/auth/me/"


class TestTokenObtain:
    def test_valid_credentials_return_token_pair(self, api_client, user):
        response = api_client.post(
            TOKEN_URL, {"username": user.username, "password": DEFAULT_PASSWORD}
        )

        assert response.status_code == 200
        assert response.json()["success"] is True
        assert set(response.json()["data"]) == {"access", "refresh"}

    def test_invalid_credentials_return_401_envelope(self, api_client, user):
        response = api_client.post(TOKEN_URL, {"username": user.username, "password": "nope"})

        assert response.status_code == 401
        assert response.json() == {
            "success": False,
            "error": {"code": "authentication_failed", "message": "Invalid username or password."},
        }

    def test_missing_fields_return_validation_error(self, api_client):
        response = api_client.post(TOKEN_URL, {})

        body = response.json()
        assert response.status_code == 400
        assert body["error"]["code"] == "validation_error"
        assert set(body["error"]["details"]) == {"username", "password"}

    def test_get_is_not_allowed(self, api_client):
        response = api_client.get(TOKEN_URL)

        assert response.status_code == 405
        assert response.json()["error"]["code"] == "method_not_allowed"

    def test_login_is_throttled(self, api_client, user, monkeypatch):
        monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {"auth_login": "2/minute"})
        bad_credentials = {"username": user.username, "password": "bad"}

        for _ in range(2):
            api_client.post(TOKEN_URL, bad_credentials)
        response = api_client.post(TOKEN_URL, bad_credentials)

        assert response.status_code == 429
        assert response.json()["error"]["code"] == "throttled"


class TestTokenRefresh:
    def test_valid_refresh_returns_new_access(self, api_client, user):
        refresh = str(RefreshToken.for_user(user))

        response = api_client.post(REFRESH_URL, {"refresh": refresh})

        assert response.status_code == 200
        assert response.json()["data"]["access"]

    def test_invalid_refresh_returns_401(self, api_client):
        response = api_client.post(REFRESH_URL, {"refresh": "garbage"})

        assert response.status_code == 401
        assert response.json()["error"]["code"] == "authentication_failed"


class TestCurrentUser:
    def test_requires_authentication(self, api_client):
        response = api_client.get(ME_URL)

        assert response.status_code == 401
        assert response.json()["error"]["code"] == "not_authenticated"

    def test_rejects_invalid_bearer_token(self, api_client):
        api_client.credentials(HTTP_AUTHORIZATION="Bearer invalid.token.value")

        response = api_client.get(ME_URL)

        assert response.status_code == 401
        assert response.json()["success"] is False

    def test_returns_profile_without_sensitive_fields(self, authenticated_client, user):
        response = authenticated_client.get(ME_URL)

        data = response.json()["data"]
        assert response.status_code == 200
        assert data["id"] == user.pk
        assert data["username"] == "alice"
        assert "password" not in data
        assert "is_superuser" not in data
