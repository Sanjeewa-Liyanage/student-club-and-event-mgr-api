"""Project-wide pytest fixtures."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient

DEFAULT_PASSWORD = "S3cure-Test-Passw0rd!"


@pytest.fixture(autouse=True)
def _clear_cache() -> None:
    """Isolate throttling and cache state between tests."""
    cache.clear()


@pytest.fixture
def api_client() -> APIClient:
    return APIClient()


@pytest.fixture
def user_factory(db: None) -> Callable[..., Any]:
    """Create users with a known password (`DEFAULT_PASSWORD` unless overridden)."""
    user_model = get_user_model()
    counter = {"n": 0}

    def create(**overrides: Any) -> Any:
        counter["n"] += 1
        password = overrides.pop("password", DEFAULT_PASSWORD)
        fields = {
            "username": f"user{counter['n']}",
            "email": f"user{counter['n']}@example.com",
            **overrides,
        }
        return user_model.objects.create_user(password=password, **fields)

    return create


@pytest.fixture
def user(user_factory: Callable[..., Any]) -> Any:
    return user_factory(username="alice", email="alice@example.com", first_name="Alice")


@pytest.fixture
def authenticated_client(api_client: APIClient, user: Any) -> APIClient:
    """API client carrying a valid JWT access token for `user`."""
    from rest_framework_simplejwt.tokens import RefreshToken

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return api_client
