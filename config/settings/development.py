"""Local development settings."""

from __future__ import annotations

from config.settings.base import *  # noqa: F403
from config.settings.base import REST_FRAMEWORK, SECRET_KEY, env
from infrastructure.database.config import build_mysql_config
from infrastructure.logging.config import build_logging_config

DEBUG = env.bool("DEBUG", default=True)

# A throwaway key keeps local setup friction-free. It is clearly marked insecure
# and is rejected by production settings.
SECRET_KEY = SECRET_KEY or "django-insecure-development-only-key-do-not-use-in-production"

ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

DATABASES = {"default": build_mysql_config(env, required=False)}

CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=["http://localhost:3000"])

# Browsable API for manual exploration during development only.
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_RENDERER_CLASSES": (
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ),
}

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

API_DOCS_ENABLED = env.bool("API_DOCS_ENABLED", default=True)

LOGGING = build_logging_config(level=env.str("LOG_LEVEL", default="DEBUG").upper())
