"""MySQL connection configuration built from environment variables."""

from __future__ import annotations

from typing import Any

import environ
from django.core.exceptions import ImproperlyConfigured

_REQUIRED_VARIABLES = ("DB_NAME", "DB_USER", "DB_PASSWORD")


def build_mysql_config(env: environ.Env, *, required: bool) -> dict[str, Any]:
    """Return a Django `DATABASES` entry for MySQL.

    Args:
        env: The environment reader.
        required: When True, missing credentials raise `ImproperlyConfigured`
            immediately (production). When False, missing values are left
            empty and Django reports the error on first database access
            (development, so `check`/`--help` work before MySQL is configured).
    """
    if required:
        missing = [name for name in _REQUIRED_VARIABLES if not env.str(name, default="")]
        if missing:
            raise ImproperlyConfigured(
                f"Missing required database environment variables: {', '.join(missing)}"
            )

    return {
        "ENGINE": "django.db.backends.mysql",
        "NAME": env.str("DB_NAME", default=""),
        "USER": env.str("DB_USER", default=""),
        "PASSWORD": env.str("DB_PASSWORD", default=""),
        "HOST": env.str("DB_HOST", default="localhost"),
        "PORT": env.str("DB_PORT", default="3306"),
        "CONN_MAX_AGE": env.int("DB_CONN_MAX_AGE", default=60),
        "CONN_HEALTH_CHECKS": True,
        "ATOMIC_REQUESTS": False,  # Transactions are managed explicitly in services.
        "OPTIONS": {
            "charset": "utf8mb4",
            "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
        },
    }
