"""URL routes for the authentication module (mounted at /api/v1/auth/)."""

from django.urls import path

from modules.authentication.views.auth_views import (
    CurrentUserView,
    TokenObtainView,
    TokenRefreshView,
)

app_name = "authentication"

urlpatterns = [
    path("token/", TokenObtainView.as_view(), name="token-obtain"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("me/", CurrentUserView.as_view(), name="current-user"),
]
