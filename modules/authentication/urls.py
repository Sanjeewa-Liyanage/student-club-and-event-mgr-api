"""URL routes for the authentication module (mounted at /api/v1/auth/)."""

from django.urls import include, path

from modules.authentication.views.auth_views import (
    ChangePasswordView,
    CurrentUserView,
    TokenObtainView,
    TokenRefreshView,
)
from modules.authentication.views.google import GoogleView
from modules.authentication.views.password_reset import (
    ForgotPasswordView,
    ResetPasswordView,
    VerifyOTPView,
)
from modules.authentication.views.user_views import UserRegistrationView

app_name = "authentication"

auth_patterns = [
    path("change-password/", ChangePasswordView.as_view(), name="change-password"),
    path("token/", TokenObtainView.as_view(), name="token-obtain"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("me/", CurrentUserView.as_view(), name="current-user"),
    path("register/", UserRegistrationView.as_view(), name="register"),
]

urlpatterns = [
    *auth_patterns,
    path("google/", GoogleView.as_view(), name="google"),
    path("forgot-password/", ForgotPasswordView.as_view(), name="forgot-password"),
    path("reset-password/", ResetPasswordView.as_view(), name="reset-password"),
    path("verify-otp/", VerifyOTPView.as_view(), name="verify-otp"),
    path("users/", include("modules.authentication.user_urls")),
]
