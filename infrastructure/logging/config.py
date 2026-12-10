"""Builds the Django `LOGGING` dictionary."""

from __future__ import annotations

from typing import Any


def build_logging_config(*, level: str = "INFO") -> dict[str, Any]:
    """Return a console logging configuration with redaction and request IDs."""
    filters = ["request_id", "redact_sensitive"]
    return {
        "version": 1,
        "disable_existing_loggers": False,
        "filters": {
            "request_id": {"()": "infrastructure.logging.filters.RequestIDFilter"},
            "redact_sensitive": {"()": "infrastructure.logging.filters.SensitiveDataFilter"},
        },
        "formatters": {
            "standard": {
                "format": "%(asctime)s %(levelname)s [%(name)s] [req:%(request_id)s] %(message)s",
            },
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "standard",
                "filters": filters,
            },
        },
        "root": {"handlers": ["console"], "level": "WARNING"},
        "loggers": {
            "django": {"handlers": ["console"], "level": "INFO", "propagate": False},
            # Never log SQL parameters outside explicit local debugging.
            "django.db.backends": {"handlers": ["console"], "level": "WARNING", "propagate": False},
            "config": {"handlers": ["console"], "level": level, "propagate": False},
            "modules": {"handlers": ["console"], "level": level, "propagate": False},
            "shared": {"handlers": ["console"], "level": level, "propagate": False},
            "infrastructure": {"handlers": ["console"], "level": level, "propagate": False},
            "integration": {"handlers": ["console"], "level": level, "propagate": False},
        },
    }
