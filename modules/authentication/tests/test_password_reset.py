import re
from datetime import timedelta

import pytest
from django.core import mail
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from conftest import DEFAULT_PASSWORD
from modules.authentication.models import PasswordReset
from modules.authentication.services import password_reset

pytestmark = pytest.mark.django_db
FORGOT = "/api/v1/auth/forgot-password/"
RESET = "/api/v1/auth/reset-password/"
VERIFY = "/api/v1/auth/verify-otp/"
NEW = "Another-Long!Password42"


@pytest.fixture(autouse=True)
def configure_mail(settings, monkeypatch):
    settings.EMAIL_HOST_USER = settings.DEFAULT_FROM_EMAIL = "sender@example.com"
    settings.EMAIL_HOST_PASSWORD = "test-only"
    monkeypatch.setattr(password_reset._workers, "submit", lambda fn, *args: fn(*args))


@pytest.fixture
def request_code(api_client, django_capture_on_commit_callbacks):
    def send(email):
        with django_capture_on_commit_callbacks(execute=True):
            return api_client.post(FORGOT, {"email": email})

    return send


@pytest.fixture
def payload(request_code, user):
    assert request_code(user.email.upper()).status_code == 200
    assert mail.outbox[0].to == [user.email]
    code = re.search(r"\b[0-9]{6}\b", mail.outbox[0].body)[0]
    assert PasswordReset.objects.get().digest != code
    return dict(email=user.email, otp=code)


@pytest.fixture
def verified(api_client, payload):
    response = api_client.post(VERIFY, payload)
    assert response.status_code == 200
    assert "no-store" in response["Cache-Control"]
    assert api_client.post(VERIFY, payload).status_code == 400
    return dict(
        email=payload["email"],
        reset_token=response.json()["data"]["reset_token"],
        new_password=NEW,
        new_password_confirm=NEW,
    )


def test_cannot_skip_verification(api_client, payload, user):
    data = dict(payload, new_password=NEW, new_password_confirm=NEW)
    assert api_client.post(RESET, data).status_code == 400
    assert api_client.post(RESET, dict(data, reset_token="x" * 43)).status_code == 400
    user.refresh_from_db()
    assert user.check_password(DEFAULT_PASSWORD)


def test_invalid_reset_token(api_client, verified, user_factory):
    assert api_client.post(RESET, dict(verified, email=user_factory().email)).status_code == 400
    assert api_client.post(RESET, dict(verified, reset_token="x" * 43)).status_code == 400
    PasswordReset.objects.update(verified_at=timezone.now() - timedelta(minutes=6))
    assert api_client.post(RESET, verified).status_code == 400


def test_resend_revokes_token(api_client, verified, request_code):
    PasswordReset.objects.update(issued_at=timezone.now() - timedelta(minutes=2))
    request_code(verified["email"])
    assert api_client.post(RESET, verified).status_code == 400


def test_password_reset(api_client, user, verified):
    token = RefreshToken.for_user(user)
    access = str(token.access_token)
    assert api_client.post(RESET, verified).status_code == 200
    assert api_client.post(RESET, verified).status_code == 400
    user.refresh_from_db()
    assert user.check_password(NEW)
    assert not user.check_password(DEFAULT_PASSWORD)
    assert (
        api_client.post("/api/v1/auth/token/refresh/", {"refresh": str(token)}).status_code == 401
    )
    assert (
        api_client.get("/api/v1/auth/me/", HTTP_AUTHORIZATION=f"Bearer {access}").status_code == 401
    )
    assert (
        api_client.post("/api/v1/auth/token/", {"email": user.email, "password": NEW}).status_code
        == 200
    )


def test_attempt_limit(api_client, payload):
    wrong = f"{(int(payload['otp']) + 1) % 1000000:06d}"
    for _ in range(5):
        assert api_client.post(VERIFY, {**payload, "otp": wrong}).status_code == 400
    assert api_client.post(VERIFY, payload).status_code == 400


def test_expired(api_client, payload):
    PasswordReset.objects.update(issued_at=timezone.now() - timedelta(minutes=11))
    assert api_client.post(VERIFY, payload).status_code == 400


def test_resend(request_code, user, api_client, monkeypatch):
    codes = iter([123, 456])
    monkeypatch.setattr(password_reset.secrets, "randbelow", lambda n: next(codes))
    request_code(user.email)
    request_code(user.email)
    assert len(mail.outbox) == 1
    PasswordReset.objects.update(issued_at=timezone.now() - timedelta(minutes=2))
    request_code(user.email)
    assert len(mail.outbox) == 2
    data = dict(email=user.email)
    assert api_client.post(VERIFY, {**data, "otp": "000123"}).status_code == 400
    assert api_client.post(VERIFY, {**data, "otp": "000456"}).status_code == 200


def test_private_response(request_code, user_factory, user):
    inactive = user_factory(is_active=False)
    expected = request_code(user.email).json()
    assert request_code("unknown@example.com").json() == expected
    assert request_code(inactive.email).json() == expected
    assert len(mail.outbox) == 1


def test_password_validation(api_client, verified):
    payload = verified
    for value in ("123", DEFAULT_PASSWORD):
        data = dict(payload, new_password=value, new_password_confirm=value)
        assert api_client.post(RESET, data).status_code == 400
    assert (
        api_client.post(RESET, dict(payload, new_password_confirm="different")).status_code == 400
    )
    assert api_client.post(RESET, payload).status_code == 200


def test_no_credentials(settings, request_code, user):
    settings.EMAIL_HOST_PASSWORD = ""
    assert request_code(user.email).status_code == 503
    assert not mail.outbox
