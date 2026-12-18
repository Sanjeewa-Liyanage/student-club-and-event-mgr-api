import pytest
from django.conf import settings
from django.contrib.auth import get_user_model

from modules.authentication.models import User

pytestmark = pytest.mark.django_db


def test_custom_user_model_is_active_auth_user_model():
    assert settings.AUTH_USER_MODEL == "authentication.User"
    assert get_user_model() is User


def test_create_user_hashes_password():
    user = User.objects.create_user(
        username="bob", email="bob@example.com", password="plain-Text-123"
    )

    assert user.password != "plain-Text-123"
    assert user.check_password("plain-Text-123")
    assert not user.is_staff
    assert not user.is_superuser


def test_create_superuser_sets_admin_flags():
    admin = User.objects.create_superuser(
        username="root", email="r@example.com", password="x-Y-z-123"
    )

    assert admin.is_admin()
    assert admin.is_staff
    assert admin.is_superuser


def test_str_returns_username():
    assert str(User(username="carol")) == "carol"
