"""User creation and management operations."""

from __future__ import annotations

from django.db import transaction

from modules.authentication.models import StudentProfile, User


def register_user(
    *,
    username: str,
    email: str,
    password: str,
    profile: dict,
    first_name: str = "",
    last_name: str = "",
) -> User:
    """Create a regular user with a properly hashed password."""
    return create_account(
        username=username,
        email=email,
        password=password,
        profile=profile,
        first_name=first_name,
        last_name=last_name,
        role=User.Role.STUDENT,
    )


@transaction.atomic
def create_account(
    *,
    username: str,
    email: str,
    password: str,
    role: str,
    profile: dict | None = None,
    first_name: str = "",
    last_name: str = "",
    is_active: bool = True,
) -> User:
    user = User.objects.create_user(
        role=role,
        is_active=is_active,
        username=username,
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
    )

    if profile is not None:
        StudentProfile.objects.create(user=user, **profile)
    return user


def change_password(*, user: User, new_password: str) -> None:
    user.set_password(new_password)
    user.save(update_fields=["password"])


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
