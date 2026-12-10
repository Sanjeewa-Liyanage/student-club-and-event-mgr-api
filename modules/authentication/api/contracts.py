"""Public operations other modules may call.

Contracts never return ORM instances or QuerySets — only DTOs and primitives.
"""

from __future__ import annotations

from modules.authentication.api.dto import UserDTO
from modules.authentication.models import User
from modules.authentication.selectors import user_selector


def _to_dto(user: User) -> UserDTO:
    return UserDTO(
        id=user.pk,
        username=user.get_username(),
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        is_active=user.is_active,
    )


def get_user(user_id: int) -> UserDTO | None:
    """Return the user identified by `user_id` as a DTO, or None if absent."""
    user = user_selector.get_user_by_id(user_id)
    return _to_dto(user) if user is not None else None


def user_exists(user_id: int) -> bool:
    """Return True if a user with `user_id` exists."""
    return user_selector.user_exists(user_id)


__all__ = ["get_user", "user_exists"]
