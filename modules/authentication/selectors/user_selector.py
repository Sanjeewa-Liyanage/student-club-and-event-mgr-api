"""User read operations."""

from __future__ import annotations

from django.db.models import Q, QuerySet, Value
from django.db.models.functions import Concat

from modules.authentication.models import User


def list_users(
    *, search: str = "", role: str | None = None, is_active: bool | None = None
) -> QuerySet[User]:
    """Return all users in a stable order."""
    users = User.objects.select_related("profile").order_by("id")
    if role:
        users = users.filter(role=role)
    if is_active is not None:
        users = users.filter(is_active=is_active)
    if search:
        users = users.alias(account_name=Concat("first_name", Value(" "), "last_name")).filter(
            Q(username__icontains=search)
            | Q(email__icontains=search)
            | Q(profile__full_name__icontains=search)
            | Q(account_name__icontains=search)
        )
    return users


def get_user_by_id(user_id: int) -> User | None:
    """Return the user with `user_id`, or None if it does not exist."""
    return User.objects.filter(pk=user_id).first()


def get_active_user_by_id(user_id: int) -> User | None:
    """Return the active user with `user_id`, or None."""
    return User.objects.filter(pk=user_id, is_active=True).first()


def user_exists(user_id: int) -> bool:
    """Return True if a user with `user_id` exists."""
    return User.objects.filter(pk=user_id).exists()
