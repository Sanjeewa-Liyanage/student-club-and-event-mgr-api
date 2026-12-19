"""Exercise the 15 requested operations at their exact unversioned URLs."""

import pytest

from conftest import DEFAULT_PASSWORD


@pytest.mark.django_db
def test_issue_2_endpoints(api_client, user_factory):
    profile = dict(
        registration_number="M1-01",
        full_name="Sam Silva",
        faculty="Computing",
        degree_programme="Software Engineering",
        academic_year=2,
        phone_number="0771234567",
    )
    login = dict(username="sample", password=DEFAULT_PASSWORD)
    account = dict(**login, email="sam@example.com", password_confirm=DEFAULT_PASSWORD)
    client = api_client
    result = client.post("/api/auth/register/", dict(**account, profile=profile), format="json")
    assert result.status_code == 201
    tokens = client.post("/api/auth/token/", login).json()["data"]
    refresh = client.post("/api/auth/token/refresh/", {"refresh": tokens["refresh"]})
    assert refresh.status_code == 200
    client.credentials(HTTP_AUTHORIZATION="Bearer " + refresh.json()["data"]["access"])
    me = client.get("/api/auth/me/").json()["data"]
    assert me["role"] == "STUDENT" and me["profile"] == profile
    assert client.get("/api/users/").status_code == 403
    detail = f"/api/profiles/{me['profile_id']}/"
    assert client.get(detail).json()["data"]["user_id"] == me["id"]
    assert client.patch(detail, {"academic_year": 3}).json()["data"]["academic_year"] == 3
    assert client.delete(detail).status_code == 403
    assert client.delete("/api/auth/me/").status_code == 405
    updated = client.patch("/api/auth/me/", {"username": "renamed"})
    assert updated.status_code == 200
    assert updated.json()["data"]["username"] == "renamed"
    assert client.get("/api/auth/me/").json()["data"]["username"] == "renamed"
    changed = client.post(
        "/api/auth/change-password/",
        {
            "old_password": DEFAULT_PASSWORD,
            "new_password": "Changed-Example!452",
        },
    )
    assert changed.status_code == 200

    client.credentials()
    client.force_authenticate(user_factory(role="ADMIN"))
    assert client.get("/api/profiles/").json()["data"][0]["user_id"] == me["id"]
    rows = client.get("/api/users/?search=Silva&role=STUDENT&is_active=true").json()["data"]
    assert [row["id"] for row in rows] == [me["id"]]
    assert client.delete(detail).status_code == 200
    assert client.post("/api/profiles/", dict(profile, user_id=me["id"])).status_code == 201
    body = dict(account, username="staff2", email="staff2@example.com", role="COORDINATOR")
    created = client.post("/api/users/", body, format="json")
    assert created.status_code == 201
    url = f"/api/users/{created.json()['data']['id']}/"
    assert client.get(url).json()["data"]["role"] == "COORDINATOR"
    assert client.patch(url, {"is_active": False}).json()["data"]["is_active"] is False
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404
