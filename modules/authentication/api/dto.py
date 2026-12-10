"""Data transfer objects exposed to other modules."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class UserDTO:
    """Immutable, ORM-free view of a user for inter-module communication."""

    id: int
    username: str
    email: str
    first_name: str
    last_name: str
    is_active: bool

    @property
    def full_name(self) -> str:
        """First and last name joined, or an empty string."""
        return f"{self.first_name} {self.last_name}".strip()
