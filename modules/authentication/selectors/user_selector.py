"""User read operations."""

from __future__ import annotations

from django.db.models import QuerySet

from modules.authentication.models import User


def list_users() -> QuerySet[User]:
    """Return all users in a stable order."""
    return User.objects.select_related("profile").order_by("id")


def get_user_by_id(user_id: int) -> User | None:
    """Return the user with `user_id`, or None if it does not exist."""
    return User.objects.filter(pk=user_id).first()


def get_active_user_by_id(user_id: int) -> User | None:
    """Return the active user with `user_id`, or None."""
    return User.objects.filter(pk=user_id, is_active=True).first()


def user_exists(user_id: int) -> bool:
    """Return True if a user with `user_id` exists."""
    return User.objects.filter(pk=user_id).exists()
