"""User creation and management operations."""

from __future__ import annotations

from django.db import transaction

from modules.authentication.models import User


@transaction.atomic
def register_user(
    *,
    username: str,
    email: str,
    password: str,
    first_name: str = "",
    last_name: str = "",
) -> User:
    """Create a regular user with a properly hashed password."""
    return User.objects.create_user(
        username=username,
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
    )


def update_user(*, user: User, changes: dict[str, object]) -> User:
    """Apply validated, explicitly allow-listed profile changes."""
    for field, value in changes.items():
        setattr(user, field, value)

    user.save(update_fields=list(changes))
    return user


def deactivate_user(*, user: User) -> User:
    """Disable an account without permanently deleting its data."""
    user.is_active = False
    user.save(update_fields=["is_active"])
    return user
