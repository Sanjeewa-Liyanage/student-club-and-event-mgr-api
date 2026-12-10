"""Production settings.

Every security-relevant value must come from the environment. Missing or
insecure configuration raises `ImproperlyConfigured` at startup instead of
silently falling back to development defaults.
"""

from __future__ import annotations

from config.settings.base import *  # noqa: F403
from config.settings.base import SECRET_KEY, env
from infrastructure.database.config import build_mysql_config
from infrastructure.security.checks import require_list, require_secure_secret_key

DEBUG = False

SECRET_KEY = require_secure_secret_key(SECRET_KEY)
ALLOWED_HOSTS = require_list(env, "ALLOWED_HOSTS")
CORS_ALLOWED_ORIGINS = require_list(env, "CORS_ALLOWED_ORIGINS")
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])

DATABASES = {"default": build_mysql_config(env, required=True)}

# Interactive API docs expose the full API surface; opt in explicitly if needed.
API_DOCS_ENABLED = env.bool("API_DOCS_ENABLED", default=False)

# ---------------------------------------------------------------------------
# HTTPS & cookies
# ---------------------------------------------------------------------------
SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)
if env.bool("SECURE_PROXY_SSL_HEADER_ENABLED", default=False):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=31_536_000)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = False  # Opt in deliberately once the domain is ready.

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = True
