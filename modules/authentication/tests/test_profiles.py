import pytest
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import CommandError

from conftest import DEFAULT_PASSWORD
from modules.authentication.models import StudentProfile, User

pytestmark = pytest.mark.django_db
URL = "/api/profiles/"
DATA = dict(
    registration_number="ST001",
    full_name="Sam Silva",
    faculty="Science",
    degree_programme="Computing",
    academic_year=1,
    phone_number="0701234567",
)


@pytest.mark.parametrize("as_admin", [True, False])
def test_crud(api_client, user, user_factory, as_admin):
    actor = user_factory(role="ADMIN") if as_admin else user
    api_client.force_authenticate(actor)
    body = dict(DATA, user_id=user.pk) if as_admin else DATA
    response = api_client.post(URL, body)
    assert response.status_code == 201, response.content
    data = response.json()["data"]
    assert data["user_id"] == user.pk
    assert api_client.post(URL, body).status_code == 400
    detail = f"/api/v1/profiles/{data['id']}/"
    assert api_client.get(detail).json()["data"] == data
    if as_admin:
        assert api_client.get(URL).json()["data"] == [data]
    else:
        assert api_client.get(URL).status_code == 403
        assert api_client.get("/api/v1/auth/me/").json()["data"]["profile_id"] == data["id"]
    for disallowed in ({"role": "ADMIN"}, {"user_id": actor.pk}, {"is_active": False}):
        assert api_client.patch(detail, dict(disallowed, full_name="Changed")).status_code == 400
    assert api_client.patch(detail, {"academic_year": 0}).status_code == 400
    assert api_client.patch(detail, {"academic_year": 2}).json()["data"]["academic_year"] == 2
    if not as_admin:
        assert api_client.delete(detail).status_code == 403
        assert StudentProfile.objects.filter(pk=data["id"]).exists()
        api_client.force_authenticate(user_factory(role="ADMIN"))
    assert api_client.delete(detail).status_code == 200
    assert api_client.get(detail).status_code == 404
    assert User.objects.filter(pk=user.pk).exists()


@pytest.mark.parametrize("role", ["STUDENT", "COORDINATOR"])
def test_private_profiles(api_client, user, user_factory, role):
    profile = StudentProfile.objects.create(user=user, **DATA)
    path = f"{URL}{profile.pk}/"
    assert api_client.get(path).status_code == 401
    actor = user_factory(role=role)
    api_client.force_authenticate(actor)
    for response in (
        api_client.get(URL),
        api_client.get(path),
        api_client.patch(path, {"full_name": "Other"}),
        api_client.delete(path),
        api_client.get(f"/api/users/{user.pk}/"),
    ):
        assert response.status_code in (403, 404)
        assert user.email not in response.content.decode()
        assert profile.phone_number not in response.content.decode()
    assert (
        api_client.post(URL, dict(DATA, user_id=user.pk, registration_number="Other")).status_code
        == 403
    )
    profile.refresh_from_db()
    assert profile.full_name == DATA["full_name"]


def test_create_validation(api_client, user, user_factory):
    admin = user_factory(role="ADMIN")
    api_client.force_authenticate(admin)
    assert api_client.post(URL, DATA).status_code == 400
    assert api_client.post(URL, dict(DATA, user_id=admin.pk)).status_code == 400
    StudentProfile.objects.create(user=user, **DATA)
    result = api_client.post(URL, dict(DATA, user_id=user_factory().pk))
    assert "registration_number" in result.json()["error"]["details"]


def test_conditional_delete(api_client, user, user_factory):
    admin = user_factory(role="ADMIN")
    api_client.force_authenticate(admin)
    assert api_client.delete(f"/api/users/{admin.pk}/").status_code == 403
    profile = StudentProfile.objects.create(user=user, **DATA)
    group = Group.objects.create(name="Example membership")
    user.groups.add(group)
    path = f"/api/users/{user.pk}/"
    response = api_client.delete(path)
    assert response.status_code == 200
    assert "deactivated" in response.json()["message"]
    user.refresh_from_db()
    assert not user.is_active
    assert user.groups.filter(pk=group.pk).exists()
    profile.refresh_from_db()
    user.groups.clear()
    assert api_client.delete(path).status_code == 204
    assert not StudentProfile.objects.filter(pk=profile.pk).exists()


def test_seed(monkeypatch):
    monkeypatch.setenv("SEED_USERS_PASSWORD", DEFAULT_PASSWORD)
    call_command("seed_users")
    monkeypatch.delenv("SEED_USERS_PASSWORD")
    call_command("seed_users")
    assert [User.objects.filter(role=r).count() for r in User.Role.values] == [1, 2, 5]
    assert StudentProfile.objects.count() == 5
    assert all(u.check_password(DEFAULT_PASSWORD) for u in User.objects.all())


def test_seed_conflict_rolls_back(user_factory):
    user_factory(username="demo_student5")
    with pytest.raises(CommandError):
        call_command("seed_users")
    assert User.objects.count() == 1
