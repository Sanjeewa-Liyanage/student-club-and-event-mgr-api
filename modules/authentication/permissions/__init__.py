"""Public permission classes for use by other modules."""

from modules.authentication.permissions.roles import (
    IsAdmin,
    IsAdminOrCoordinator,
    IsCoordinator,
    IsOwnerOrAdmin,
    IsStudent,
)

__all__ = ["IsAdmin", "IsAdminOrCoordinator", "IsCoordinator", "IsOwnerOrAdmin", "IsStudent"]
