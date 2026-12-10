import pytest
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from conftest import DEFAULT_PASSWORD
from modules.authentication.exceptions import InvalidCredentialsError, InvalidTokenError
from modules.authentication.services.token_service import obtain_token_pair, refresh_token_pair

pytestmark = pytest.mark.django_db


def test_obtain_token_pair_issues_tokens_for_user(user):
    tokens = obtain_token_pair(username=user.username, password=DEFAULT_PASSWORD)

    assert AccessToken(tokens.access)["user_id"] == str(user.pk)
    user.refresh_from_db()
    assert user.last_login is not None


@pytest.mark.parametrize("password", ["wrong-password", ""])
def test_obtain_token_pair_rejects_bad_password(user, password):
    with pytest.raises(InvalidCredentialsError):
        obtain_token_pair(username=user.username, password=password)


def test_obtain_token_pair_rejects_unknown_user():
    with pytest.raises(InvalidCredentialsError):
        obtain_token_pair(username="nobody", password=DEFAULT_PASSWORD)


def test_obtain_token_pair_rejects_inactive_user(user_factory):
    inactive = user_factory(is_active=False)

    with pytest.raises(InvalidCredentialsError):
        obtain_token_pair(username=inactive.username, password=DEFAULT_PASSWORD)


def test_refresh_token_pair_issues_new_access_token(user):
    refresh = str(RefreshToken.for_user(user))

    tokens = refresh_token_pair(refresh=refresh)

    assert AccessToken(tokens.access)["user_id"] == str(user.pk)
    assert tokens.refresh == refresh


def test_refresh_token_pair_rejects_malformed_token():
    with pytest.raises(InvalidTokenError):
        refresh_token_pair(refresh="not-a-jwt")


def test_refresh_token_pair_rejects_access_token(user):
    access = str(RefreshToken.for_user(user).access_token)

    with pytest.raises(InvalidTokenError):
        refresh_token_pair(refresh=access)


def test_refresh_token_pair_rejects_deactivated_user(user):
    refresh = str(RefreshToken.for_user(user))
    user.is_active = False
    user.save(update_fields=["is_active"])

    with pytest.raises(InvalidTokenError):
        refresh_token_pair(refresh=refresh)
