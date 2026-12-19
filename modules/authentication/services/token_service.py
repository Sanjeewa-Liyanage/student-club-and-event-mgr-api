"""JWT issuance and refresh.

Services are HTTP-agnostic: they receive plain values and return plain values
or raise module exceptions.
"""

from __future__ import annotations

from dataclasses import dataclass

from django.contrib.auth import authenticate
from django.contrib.auth.models import update_last_login
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings as jwt_settings
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.utils import get_md5_hash_password

from modules.authentication.exceptions import InvalidCredentialsError, InvalidTokenError
from modules.authentication.models import User
from modules.authentication.selectors.user_selector import get_active_user_by_id


@dataclass(frozen=True)
class TokenPair:
    """An access/refresh JWT pair."""

    access: str
    refresh: str


def obtain_token_pair(
    *, password: str, username: str | None = None, email: str | None = None
) -> TokenPair:
    """Authenticate credentials and issue a new token pair.

    Raises:
        InvalidCredentialsError: if the credentials are wrong or the user is inactive.
    """
    user = authenticate(request=None, username=username, email=email, password=password)
    return issue_token_pair(user)


def issue_token_pair(user: User | None) -> TokenPair:
    """Issue application tokens after the caller has verified the identity."""
    if user is None or not user.is_active:
        raise InvalidCredentialsError()

    refresh = RefreshToken.for_user(user)
    if jwt_settings.UPDATE_LAST_LOGIN:
        update_last_login(sender=None, user=user)
    return TokenPair(access=str(refresh.access_token), refresh=str(refresh))


def refresh_token_pair(*, refresh: str) -> TokenPair:
    """Issue a new access token from a valid refresh token.

    The account is re-checked so that deactivated users cannot keep refreshing.

    Raises:
        InvalidTokenError: if the token is invalid/expired or the user is no longer active.
    """
    try:
        token = RefreshToken(refresh)
    except TokenError as exc:
        raise InvalidTokenError() from exc

    user_id = token.payload.get(jwt_settings.USER_ID_CLAIM)
    user = get_active_user_by_id(int(user_id)) if user_id is not None else None
    if user is None:
        raise InvalidTokenError()
    if jwt_settings.CHECK_REVOKE_TOKEN and token.get(
        jwt_settings.REVOKE_TOKEN_CLAIM
    ) != get_md5_hash_password(user.password):
        raise InvalidTokenError()

    return TokenPair(access=str(token.access_token), refresh=refresh)
