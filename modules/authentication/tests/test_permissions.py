from types import SimpleNamespace

import pytest
from django.contrib.auth.models import AnonymousUser

from modules.authentication.api.permissions import (
    IsAdmin,
    IsAdminOrCoordinator,
    IsCoordinator,
    IsOwnerOrAdmin,
    IsStudent,
)
from modules.authentication.models import User


@pytest.mark.parametrize("role", User.Role.values)
def test_permissions(role):
    user = User(pk=1, role=role)
    request = SimpleNamespace(user=user)
    assert IsAdmin().has_permission(request, None) == user.is_admin() == (role == "ADMIN")
    assert IsStudent().has_permission(request, None) == user.is_student() == (role == "STUDENT")
    assert (
        IsCoordinator().has_permission(request, None)
        == user.is_coordinator()
        == (role == "COORDINATOR")
    )
    assert IsAdminOrCoordinator().has_permission(request, None) == (role != "STUDENT")
    permission = IsOwnerOrAdmin()
    assert permission.has_object_permission(request, None, SimpleNamespace(user_id=1))
    assert (
        permission.has_object_permission(request, None, SimpleNamespace(owner_id=2))
        == user.is_admin()
    )


@pytest.mark.parametrize("user", [AnonymousUser(), User(is_active=False, role="ADMIN")])
def test_denies_anonymous_and_inactive(user):
    for permission in (IsAdmin, IsCoordinator, IsStudent, IsAdminOrCoordinator, IsOwnerOrAdmin):
        assert not permission().has_permission(SimpleNamespace(user=user), None)
