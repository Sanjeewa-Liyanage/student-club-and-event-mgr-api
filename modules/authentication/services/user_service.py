"""User creation and management operations."""

from __future__ import annotations

from django.db import transaction

from modules.authentication.models import StudentProfile, User
from shared.exceptions import NotFoundError, PermissionDeniedError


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
    password: str | None,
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


@transaction.atomic
def delete_user(*, actor: User, user_id: int) -> User | None:
    """Return the retained account when related records prevent deletion."""
    if not actor.is_admin() or actor.pk == user_id:
        raise PermissionDeniedError()
    user = User.objects.select_for_update().filter(pk=user_id).first()
    if user is None:
        raise NotFoundError("User not found.")
    if user.has_dependent_records():
        user.deactivate()
        return user
    user.delete()
    return None
