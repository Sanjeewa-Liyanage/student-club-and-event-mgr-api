"""Configuration safety: test isolation, production guards, request IDs, log redaction."""

import logging

import environ
import pytest
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from infrastructure.database.config import build_mysql_config
from infrastructure.logging.filters import REDACTED, SensitiveDataFilter, redact_mapping
from infrastructure.security.checks import require_list, require_secure_secret_key


def test_tests_never_use_a_non_test_database():
    database = settings.DATABASES["default"]
    if database["ENGINE"].endswith("sqlite3"):
        assert database["NAME"] in (":memory:", "file:memorydb_default?mode=memory&cache=shared")
    else:
        assert database["TEST"]["NAME"].startswith("test_")


def test_api_is_secure_by_default():
    rest = settings.REST_FRAMEWORK
    assert rest["DEFAULT_PERMISSION_CLASSES"] == ("rest_framework.permissions.IsAuthenticated",)
    assert "JWTAuthentication" in rest["DEFAULT_AUTHENTICATION_CLASSES"][0]


class TestProductionGuards:
    @pytest.mark.parametrize(
        "key",
        ["", "short", "django-insecure-" + "x" * 60, "a" * 60],
    )
    def test_rejects_insecure_secret_keys(self, key):
        with pytest.raises(ImproperlyConfigured):
            require_secure_secret_key(key)

    def test_accepts_strong_secret_key(self):
        key = "k7#Pq2!vZ9@mW4$tR8^yL1&nB6*cX3(hJ5)dF0_gS-eA+uI=oU~"
        assert require_secure_secret_key(key) == key

    def test_require_list_rejects_missing_and_wildcard(self, monkeypatch):
        env = environ.Env()
        monkeypatch.delenv("ALLOWED_HOSTS", raising=False)
        with pytest.raises(ImproperlyConfigured, match="ALLOWED_HOSTS"):
            require_list(env, "ALLOWED_HOSTS")

        monkeypatch.setenv("ALLOWED_HOSTS", "*")
        with pytest.raises(ImproperlyConfigured, match=r"\*"):
            require_list(env, "ALLOWED_HOSTS")

        monkeypatch.setenv("ALLOWED_HOSTS", "api.example.com, ")
        assert require_list(env, "ALLOWED_HOSTS") == ["api.example.com"]

    def test_production_database_config_requires_credentials(self, monkeypatch):
        for name in ("DB_NAME", "DB_USER", "DB_PASSWORD"):
            monkeypatch.delenv(name, raising=False)

        with pytest.raises(ImproperlyConfigured, match="DB_NAME, DB_USER, DB_PASSWORD"):
            build_mysql_config(environ.Env(), required=True)


@pytest.mark.django_db
def test_request_id_is_generated_and_propagated(client):
    generated = client.get("/api/v1/health/")
    propagated = client.get("/api/v1/health/", HTTP_X_REQUEST_ID="abc12345-trace")
    rejected = client.get("/api/v1/health/", HTTP_X_REQUEST_ID="bad id\nwith newline")

    assert len(generated["X-Request-ID"]) == 32
    assert propagated["X-Request-ID"] == "abc12345-trace"
    assert rejected["X-Request-ID"] != "bad id\nwith newline"


class TestLogRedaction:
    def _filtered_message(self, msg, *args):
        record = logging.LogRecord("t", logging.INFO, __file__, 1, msg, args, None)
        SensitiveDataFilter().filter(record)
        return record.getMessage()

    def test_redacts_key_value_pairs_and_bearer_tokens(self):
        message = self._filtered_message(
            "login password=%s token: %s header Authorization: Bearer %s",
            "hunter2",
            "abc.def",
            "eyJhbGciOi.payload.sig",
        )

        assert "hunter2" not in message
        assert "abc.def" not in message
        assert "eyJhbGciOi" not in message
        assert REDACTED in message

    def test_redacts_json_style_values(self):
        message = self._filtered_message('payload {"refresh": "r.t.v", "username": "alice"}')

        assert "r.t.v" not in message
        assert "alice" in message

    def test_redact_mapping_is_recursive(self):
        data = {"username": "alice", "nested": {"Password": "x"}}

        assert redact_mapping(data) == {"username": "alice", "nested": {"Password": REDACTED}}
