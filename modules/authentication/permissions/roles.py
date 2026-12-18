from rest_framework.permissions import BasePermission

from modules.authentication.models import User


class _RolePermission(BasePermission):
    roles = ()

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and user.role in self.roles)


class IsAdmin(_RolePermission):
    roles = (User.Role.ADMIN,)


class IsCoordinator(_RolePermission):
    roles = (User.Role.COORDINATOR,)


class IsStudent(_RolePermission):
    roles = (User.Role.STUDENT,)


class IsAdminOrCoordinator(_RolePermission):
    roles = (User.Role.ADMIN, User.Role.COORDINATOR)


class IsOwnerOrAdmin(BasePermission):
    """For user records and objects with an owner or user foreign key."""

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active)

    def has_object_permission(self, request, view, obj):
        if not self.has_permission(request, view):
            return False
        user = request.user
        if user.is_admin():
            return True
        if isinstance(obj, User):
            return obj == user
        owner_id = getattr(obj, "owner_id", getattr(obj, "user_id", None))
        return owner_id is not None and owner_id == user.pk
