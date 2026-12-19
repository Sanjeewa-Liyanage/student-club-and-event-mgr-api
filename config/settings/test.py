"""Isolated test settings.

By default tests use an in-memory SQLite database, so they can never touch a
development or production MySQL database. Set TEST_USE_MYSQL=True to run the
suite against MySQL; Django then creates and drops a separate `test_<DB_NAME>`
database and never writes to DB_NAME itself.
"""

from __future__ import annotations

from config.settings.base import *  # noqa: F403
from config.settings.base import REST_FRAMEWORK, env
from infrastructure.database.config import build_mysql_config
from infrastructure.logging.config import build_logging_config

DEBUG = False
SECRET_KEY = "test-only-secret-key-not-used-outside-the-test-suite-0123456789"  # noqa: S105
ALLOWED_HOSTS = ["testserver", "localhost"]

if env.bool("TEST_USE_MYSQL", default=False):
    _mysql = build_mysql_config(env, required=True)
    _mysql["TEST"] = {"NAME": f"test_{_mysql['NAME']}"}
    DATABASES = {"default": _mysql}
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}

# Fast hashing keeps the suite quick; production hashers are configured in base.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

CORS_ALLOWED_ORIGINS = ["http://localhost:3000"]

REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_THROTTLE_RATES": {
        **REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"],
        "auth_login": "1000/minute",
        "auth_register": "1000/hour",
    },
}

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

API_DOCS_ENABLED = True

LOGGING = build_logging_config(level="WARNING")
