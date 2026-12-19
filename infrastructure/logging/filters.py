"""Logging filters: request correlation and sensitive-data redaction."""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping
from typing import Any

from infrastructure.logging.context import request_id_var

REDACTED = "[REDACTED]"

SENSITIVE_KEYS = frozenset(
    {
        "password",
        "password1",
        "password2",
        "new_password",
        "new_password_confirm",
        "otp",
        "credential",
        "id_token",
        "reset_token",
        "email_host_password",
        "old_password",
        "secret",
        "secret_key",
        "token",
        "access",
        "refresh",
        "authorization",
        "api_key",
        "cookie",
        "sessionid",
        "csrftoken",
    }
)

# Redacts `key=value`, `"key": "value"` and `Bearer <token>` occurrences in messages.
_KEY_VALUE_PATTERN = re.compile(
    r"(?P<key>[\"']?(?:" + "|".join(sorted(SENSITIVE_KEYS)) + r")[\"']?\s*[:=]\s*)"
    r"(?P<value>\"[^\"]*\"|'[^']*'|[^\s,;&}]+)",
    re.IGNORECASE,
)
_BEARER_PATTERN = re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)


def redact_text(text: str) -> str:
    """Mask sensitive values inside free text."""
    text = _BEARER_PATTERN.sub(rf"\1{REDACTED}", text)
    return _KEY_VALUE_PATTERN.sub(rf"\g<key>{REDACTED}", text)


def redact_mapping(data: Mapping[str, Any]) -> dict[str, Any]:
    """Return a copy of `data` with sensitive keys masked (recursively)."""
    cleaned: dict[str, Any] = {}
    for key, value in data.items():
        if str(key).lower() in SENSITIVE_KEYS:
            cleaned[key] = REDACTED
        elif isinstance(value, Mapping):
            cleaned[key] = redact_mapping(value)
        else:
            cleaned[key] = value
    return cleaned


class SensitiveDataFilter(logging.Filter):
    """Redact credentials and tokens from log messages and arguments."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:  # Never let logging break the application.
            return True
        record.msg = redact_text(message)
        record.args = None
        return True


class RequestIDFilter(logging.Filter):
    """Attach the current request ID to every log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        return True
