"""URL routes for the authentication module (mounted at /api/v1/auth/)."""

from django.urls import path

from modules.authentication.views.auth_views import (
    ChangePasswordView,
    CurrentUserView,
    TokenObtainView,
    TokenRefreshView,
)
from modules.authentication.views.user_views import (
    UserDetailView,
    UserListView,
    UserRegistrationView,
)

app_name = "authentication"

urlpatterns = [
    path("change-password/", ChangePasswordView.as_view(), name="change-password"),
    path("token/", TokenObtainView.as_view(), name="token-obtain"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("me/", CurrentUserView.as_view(), name="current-user"),
    path("register/", UserRegistrationView.as_view(), name="register"),
    path("users/", UserListView.as_view(), name="user-list"),
    path("users/<int:user_id>/", UserDetailView.as_view(), name="user-detail"),
]
