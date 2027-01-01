from rest_framework.permissions import BasePermission

from modules.clubs.models import Club


class IsClubCoordinatorOrAdmin(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and (user.is_admin() or user.is_coordinator())
        )

    def has_object_permission(self, request, view, obj):
        if not self.has_permission(request, view):
            return False
        club = obj if isinstance(obj, Club) else getattr(obj, "club", None)
        return club is not None and club.is_managed_by(request.user)
