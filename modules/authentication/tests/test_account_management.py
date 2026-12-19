import pytest
from django.contrib import admin
from django.urls import reverse
from rest_framework_simplejwt.tokens import RefreshToken

from conftest import DEFAULT_PASSWORD
from modules.authentication.models import User

pytestmark = pytest.mark.django_db
USERS = reverse("v1:authentication:user-list")
ME = reverse("v1:authentication:current-user")
CHANGE = reverse("v1:authentication:change-password")
NEW = "Different-Test-83$Pass"
PROFILE = {
    "registration_number": "REG-2026",
    "full_name": "Sam Silva",
    "faculty": "Computing",
    "degree_programme": "Software Engineering",
    "academic_year": 2,
    "phone_number": "0701234567",
}


@pytest.fixture
def admin_client(api_client, user_factory):
    api_client.force_authenticate(user=user_factory(role=User.Role.ADMIN))
    return api_client


def account(role):
    return {
        "username": "managed",
        "email": "managed@example.org",
        "role": role,
        "password": DEFAULT_PASSWORD,
        "password_confirm": DEFAULT_PASSWORD,
    }


@pytest.mark.parametrize("role", User.Role.values)
def test_create_account_and_view_own_profile(admin_client, role):
    payload = account(role)
    if role == "STUDENT":
        payload["profile"] = PROFILE
    response = admin_client.post(USERS, {**payload, "is_superuser": True, "is_staff": True})
    assert response.status_code == 201
    data = response.json()["data"]
    assert data["role"] == role
    assert not {"password", "password_confirm"} & data.keys()
    created = User.objects.get(pk=data["id"])
    assert created.check_password(DEFAULT_PASSWORD)
    assert not created.is_staff and not created.is_superuser
    admin_client.force_authenticate(user=created)
    me = admin_client.get(ME).json()["data"]
    assert me["role"] == role
    assert me["profile"] == payload.get("profile")
    assert me["full_name"] == (
        PROFILE["full_name"] if role == "STUDENT" else created.get_full_name()
    )
    assert {"first_name", "last_name"}.isdisjoint(me)


def test_invalid_creation(admin_client):
    for payload, key in [
        (account("STUDENT"), "profile"),
        (account("UNKNOWN"), "role"),
        ({**account("ADMIN"), "profile": PROFILE}, "profile"),
        ({**account("ADMIN"), "password_confirm": "invalid"}, "password_confirm"),
    ]:
        response = admin_client.post(USERS, payload)
        assert response.status_code == 400
        assert key in response.json()["error"]["details"]
    assert not User.objects.filter(username="managed").exists()


@pytest.mark.parametrize("role", ["STUDENT", "COORDINATOR"])
def test_cannot_manage_accounts(api_client, user_factory, role):
    user = user_factory(role=role)
    api_client.force_authenticate(user=user)
    assert api_client.post(USERS, account("ADMIN")).status_code == 403
    assert api_client.patch(f"{USERS}{user.pk}/", {"role": "ADMIN"}).status_code == 403
    user.refresh_from_db()
    assert user.role == role


def test_role_change_updates_access(admin_client, user):
    token = str(RefreshToken.for_user(user).access_token)
    url = f"{USERS}{user.pk}/"
    assert admin_client.patch(url, {"role": "ROOT"}).status_code == 400
    response = admin_client.patch(url, {"role": "ADMIN"})
    assert response.json()["data"]["role"] == "ADMIN"
    admin_client.force_authenticate(user=None)
    admin_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    assert admin_client.get(USERS).status_code == 200


def test_combined_search_filters_and_pagination(admin_client, user_factory):
    user_factory(first_name="Sam", last_name="Silva", role="COORDINATOR")
    result = admin_client.post(
        USERS, {**account("STUDENT"), "profile": PROFILE, "is_active": False}
    )
    pk = result.json()["data"]["id"]
    for term in ("MANAGED", "example.org", "sam silva"):
        page = admin_client.get(
            USERS,
            {
                "search": term,
                "role": "STUDENT",
                "is_active": "false",
                "page_size": 1,
            },
        ).json()
        assert page["meta"]["pagination"]["count"] == 1
        assert page["data"][0]["id"] == pk
    assert (
        admin_client.get(USERS, {"search": "Sam Silva"}).json()["meta"]["pagination"]["count"] == 2
    )
    assert len(admin_client.get(USERS, {"is_active": "true"}).json()["data"]) == 2
    assert admin_client.get(USERS, {"role": "ROOT"}).status_code == 400
    assert admin_client.get(USERS, {"is_active": "maybe"}).status_code == 400


def test_password_validation(api_client, user):
    assert api_client.post(CHANGE, {}).status_code == 401
    api_client.force_authenticate(user=user)
    for changes, key in [
        ({"old_password": "wrong"}, "old_password"),
        ({"new_password": "123"}, "new_password"),
        ({"new_password": DEFAULT_PASSWORD}, "new_password"),
        ({"new_password_confirm": "wrong"}, "new_password_confirm"),
    ]:
        payload = {"old_password": DEFAULT_PASSWORD, "new_password": NEW, **changes}
        result = api_client.post(CHANGE, payload)
        assert result.status_code == 400
        assert key in result.json()["error"]["details"]
    user.refresh_from_db()
    assert user.check_password(DEFAULT_PASSWORD)


def test_password_change_invalidates_existing_tokens(api_client, user):
    refresh = RefreshToken.for_user(user)
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
    response = api_client.post(CHANGE, {"old_password": DEFAULT_PASSWORD, "new_password": NEW})
    assert response.status_code == 200
    assert api_client.get(ME).status_code == 401
    url = reverse("v1:authentication:token-refresh")
    assert api_client.post(url, {"refresh": str(refresh)}).status_code == 401
    login = reverse("v1:authentication:token-obtain")
    assert (
        api_client.post(
            login, {"username": user.username, "password": DEFAULT_PASSWORD}
        ).status_code
        == 401
    )
    assert api_client.post(login, {"email": user.email, "password": NEW}).status_code == 200


@pytest.mark.parametrize("role", User.Role.values)
def test_own_account_boundaries(api_client, user_factory, role):
    user = user_factory(role=role)
    other = user_factory()
    api_client.force_authenticate(user)
    own = f"{USERS}{user.pk}/"
    assert api_client.delete(own).status_code == 403
    assert api_client.delete(ME).status_code == 405
    assert api_client.patch(own, {"is_active": False}).status_code == 403
    if role != "ADMIN":
        assert api_client.delete(f"{USERS}{other.pk}/").status_code == 403
    for key in ("id", "role", "is_staff", "is_active", "password", "user_id"):
        assert api_client.patch(ME, {"username": "bad", key: "1"}).status_code == 400
    assert api_client.patch(ME, {"username": other.username}).status_code == 400
    assert api_client.patch(ME, {"username": "updated"}).status_code == 200
    data = {"email": "changed@example.org"}
    assert api_client.patch(ME, data).status_code == 400
    data["current_password"] = DEFAULT_PASSWORD
    response = api_client.patch(ME, data)
    assert response.status_code == 200
    assert "current_password" not in response.json()["data"]
    user.refresh_from_db()
    assert user.username == "updated" and user.email == data["email"]
    assert user.role == role and user.is_active
    user.google_sub = "test-subject"
    user.save()
    data["email"] = "another@example.org"
    assert api_client.patch(ME, data).status_code == 400


@pytest.mark.parametrize("role", User.Role.values)
def test_admin_site_deletion_permissions(rf, user_factory, role):
    actor = user_factory(role=role, is_staff=True, is_superuser=True)
    request = rf.get("/admin/")
    request.user = actor
    management = admin.site._registry[User]
    assert not management.has_delete_permission(request, actor)
    assert management.has_delete_permission(request, user_factory()) == (role == "ADMIN")
    assert "delete_selected" not in management.get_actions(request)
