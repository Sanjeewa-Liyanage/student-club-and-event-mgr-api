import pytest
from django.urls import reverse
from rest_framework.throttling import ScopedRateThrottle

from conftest import DEFAULT_PASSWORD
from modules.authentication.models import User

pytestmark = pytest.mark.django_db

REGISTER_URL = reverse("v1:authentication:register")
USER_LIST_URL = reverse("v1:authentication:user-list")


def test_user_management_urls_are_versioned():
    assert REGISTER_URL == "/api/v1/auth/register/"
    assert USER_LIST_URL == "/api/v1/auth/users/"
    assert reverse("v1:authentication:user-detail", args=[42]) == "/api/v1/auth/users/42/"


class TestUserRegistration:
    def test_registration_creates_regular_user_with_hashed_password(self, api_client):
        response = api_client.post(
            REGISTER_URL,
            {
                "username": "new-user",
                "email": "new-user@example.com",
                "first_name": "New",
                "last_name": "User",
                "password": DEFAULT_PASSWORD,
                "password_confirm": DEFAULT_PASSWORD,
            },
        )

        assert response.status_code == 201
        data = response.json()["data"]
        assert data["username"] == "new-user"
        assert "password" not in data
        assert "password_confirm" not in data

        created_user = User.objects.get(username="new-user")
        assert created_user.check_password(DEFAULT_PASSWORD)
        assert not created_user.is_staff
        assert not created_user.is_superuser

    def test_registration_rejects_mismatched_passwords(self, api_client):
        response = api_client.post(
            REGISTER_URL,
            {
                "username": "new-user",
                "email": "new-user@example.com",
                "password": DEFAULT_PASSWORD,
                "password_confirm": "different-password",
            },
        )

        assert response.status_code == 400
        assert "password_confirm" in response.json()["error"]["details"]

    def test_registration_rejects_duplicate_username(self, api_client, user):
        response = api_client.post(
            REGISTER_URL,
            {
                "username": user.username,
                "email": "another@example.com",
                "password": DEFAULT_PASSWORD,
                "password_confirm": DEFAULT_PASSWORD,
            },
        )

        assert response.status_code == 400
        assert "username" in response.json()["error"]["details"]

    def test_registration_is_throttled(self, api_client, monkeypatch):
        monkeypatch.setattr(ScopedRateThrottle, "THROTTLE_RATES", {"auth_register": "1/hour"})
        payload = {
            "username": "first-user",
            "email": "first-user@example.com",
            "password": DEFAULT_PASSWORD,
            "password_confirm": DEFAULT_PASSWORD,
        }

        assert api_client.post(REGISTER_URL, payload).status_code == 201
        payload["username"] = "second-user"
        payload["email"] = "second-user@example.com"
        response = api_client.post(REGISTER_URL, payload)

        assert response.status_code == 429
        assert response.json()["error"]["code"] == "throttled"


class TestUserManagement:
    def test_user_list_requires_staff(self, api_client, user):
        response = api_client.get(USER_LIST_URL)

        assert response.status_code == 401

        api_client.force_authenticate(user=user)
        response = api_client.get(USER_LIST_URL)

        assert response.status_code == 403

    def test_staff_can_list_update_and_deactivate_users(self, api_client, user_factory):
        staff_user = user_factory(is_staff=True)
        target_user = user_factory(username="target-user")
        api_client.force_authenticate(user=staff_user)

        list_response = api_client.get(USER_LIST_URL)
        assert list_response.status_code == 200
        assert list_response.json()["success"] is True
        assert target_user.username in {item["username"] for item in list_response.json()["data"]}

        detail_url = reverse("v1:authentication:user-detail", args=[target_user.pk])
        update_response = api_client.patch(
            detail_url,
            {"first_name": "Updated", "is_staff": True},
        )

        assert update_response.status_code == 200
        assert update_response.json()["data"]["first_name"] == "Updated"
        assert update_response.json()["data"]["is_staff"] is True
        assert "is_superuser" not in update_response.json()["data"]

        delete_response = api_client.delete(detail_url)

        assert delete_response.status_code == 200
        target_user.refresh_from_db()
        assert not target_user.is_active

    def test_staff_update_cannot_set_superuser_status(self, api_client, user_factory):
        staff_user = user_factory(is_staff=True)
        target_user = user_factory()
        api_client.force_authenticate(user=staff_user)
        detail_url = reverse("v1:authentication:user-detail", args=[target_user.pk])

        response = api_client.patch(detail_url, {"is_superuser": True})

        assert response.status_code == 400
        target_user.refresh_from_db()
        assert not target_user.is_superuser
