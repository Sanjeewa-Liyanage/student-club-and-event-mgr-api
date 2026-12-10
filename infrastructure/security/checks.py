"""Startup guards that refuse insecure production configuration."""

from __future__ import annotations

import environ
from django.core.exceptions import ImproperlyConfigured

MIN_SECRET_KEY_LENGTH = 50
_INSECURE_PREFIXES = ("django-insecure", "test-only", "change-me", "changeme")


def require_secure_secret_key(secret_key: str) -> str:
    """Return `secret_key` if it is suitable for production, otherwise raise.

    Raises:
        ImproperlyConfigured: if the key is missing, too short or a known placeholder.
    """
    if not secret_key:
        raise ImproperlyConfigured("SECRET_KEY environment variable is required in production.")
    if len(secret_key) < MIN_SECRET_KEY_LENGTH or len(set(secret_key)) < 5:
        raise ImproperlyConfigured(
            f"SECRET_KEY must be at least {MIN_SECRET_KEY_LENGTH} random characters in production."
        )
    if secret_key.lower().startswith(_INSECURE_PREFIXES):
        raise ImproperlyConfigured("SECRET_KEY is a development/test placeholder.")
    return secret_key


def require_list(env: environ.Env, name: str) -> list[str]:
    """Read a mandatory, non-empty comma-separated environment variable.

    Raises:
        ImproperlyConfigured: if the variable is missing or empty, or contains a wildcard.
    """
    values = [value.strip() for value in env.list(name, default=[]) if value.strip()]
    if not values:
        raise ImproperlyConfigured(f"{name} environment variable is required in production.")
    if "*" in values:
        raise ImproperlyConfigured(f"{name} must not contain '*' in production.")
    return values
