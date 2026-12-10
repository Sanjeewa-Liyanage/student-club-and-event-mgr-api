from django.apps import AppConfig


class AuthenticationConfig(AppConfig):
    """Django application configuration for the authentication module."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "modules.authentication"
    label = "authentication"
    verbose_name = "Authentication"
