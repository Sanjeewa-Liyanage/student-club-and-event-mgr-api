from unittest.mock import Mock

import pytest
from google.auth.exceptions import TransportError

from modules.authentication.models import User
from modules.authentication.services.google import id_token

pytestmark = pytest.mark.django_db
URL = "/api/v1/auth/google/"
BODY = {"credential": "mock-google-token"}
PROFILE = dict(
    registration_number="S-12",
    full_name="Test Student",
    faculty="Science",
    degree_programme="Computing",
    academic_year=2,
    phone_number="0700000000",
)


@pytest.fixture
def verifier(settings, monkeypatch):
    settings.GOOGLE_CLIENT_ID = "test.apps.googleusercontent.com"
    verify = Mock(
        return_value=dict(
            sub="111", email="student@gmail.com", email_verified=True, name="Test Student"
        )
    )
    monkeypatch.setattr(id_token, "verify_oauth2_token", verify)
    return verify


def test_register_and_return(api_client, verifier, settings):
    assert api_client.get(URL).json()["data"]["client_id"] == settings.GOOGLE_CLIENT_ID
    preview = api_client.post(URL, BODY, format="json")
    assert preview.status_code == 202
    assert preview.json()["data"]["full_name"] == "Test Student"
    assert not User.objects.exists()
    assert verifier.call_args.kwargs["audience"] == settings.GOOGLE_CLIENT_ID
    assert api_client.post(URL, dict(BODY, profile={}), format="json").status_code == 400
    response = api_client.post(
        URL, dict(BODY, profile=PROFILE, role="ADMIN", email="other@gmail.com"), format="json"
    )
    assert response.status_code == 200
    user = User.objects.get()
    assert user.is_student() and not user.has_usable_password()
    assert user.email == "student@gmail.com" and user.google_sub == "111"
    assert user.profile.registration_number == "S-12"
    assert api_client.post(URL, BODY).status_code == 200
    assert User.objects.count() == 1
    token = response.json()["data"]["access"]
    me = api_client.get("/api/v1/auth/me/", HTTP_AUTHORIZATION=f"Bearer {token}").json()["data"]
    assert me["has_password"] is False and "google_sub" not in me
    user.deactivate()
    assert api_client.post(URL, BODY).status_code == 401


def test_no_email_link(api_client, verifier, user_factory):
    admin = user_factory(email="student@gmail.com", role="ADMIN")
    assert api_client.post(URL, BODY).status_code == 409
    admin.refresh_from_db()
    assert admin.google_sub is None


@pytest.mark.parametrize(
    "changes", [{"email_verified": False}, {"email": "other@example.org"}, {"sub": ""}]
)
def test_invalid_claims(api_client, verifier, changes):
    verifier.return_value.update(changes)
    assert api_client.post(URL, BODY).status_code == 401
    assert not User.objects.exists()


def test_workspace(api_client, verifier):
    verifier.return_value.update(email="person@school.edu", hd="school.edu")
    assert api_client.post(URL, BODY).status_code == 202


def test_failure(api_client, verifier, settings):
    verifier.side_effect = ValueError("invalid signature")
    assert api_client.post(URL, BODY).status_code == 401
    verifier.side_effect = TransportError("offline")
    assert api_client.post(URL, BODY).status_code == 503
    settings.GOOGLE_CLIENT_ID = ""
    assert api_client.post(URL, BODY).status_code == 503
    assert verifier.call_count == 2
    assert not User.objects.exists()
