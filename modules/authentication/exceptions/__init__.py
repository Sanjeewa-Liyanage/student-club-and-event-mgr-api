"""Authentication-specific business exceptions."""

from shared.exceptions import AuthenticationFailedError


class InvalidCredentialsError(AuthenticationFailedError):
    """Username/password combination is invalid or the account is inactive."""

    default_message = "Invalid username or password."


class InvalidTokenError(AuthenticationFailedError):
    """A supplied token is invalid, expired or belongs to an unusable account."""

    default_message = "Token is invalid or expired."


__all__ = ["InvalidCredentialsError", "InvalidTokenError"]
