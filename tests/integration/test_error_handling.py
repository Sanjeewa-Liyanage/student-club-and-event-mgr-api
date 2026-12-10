"""The central exception handler must return a consistent, non-leaky envelope."""

import pytest
from django.urls import path
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from shared.exceptions import ConflictError, NotFoundError


class _RaisingView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    exc: Exception = RuntimeError("not configured")

    def get(self, request):
        raise self.exc


urlpatterns = [
    path(
        "conflict/", _RaisingView.as_view(exc=ConflictError("Already exists.", details={"id": 1}))
    ),
    path("missing/", _RaisingView.as_view(exc=NotFoundError())),
    path("boom/", _RaisingView.as_view(exc=RuntimeError("secret internal detail"))),
]


@pytest.mark.urls(__name__)
class TestApplicationErrors:
    def test_application_error_maps_to_status_and_envelope(self, api_client):
        response = api_client.get("/conflict/")

        assert response.status_code == 409
        assert response.json() == {
            "success": False,
            "error": {"code": "conflict", "message": "Already exists.", "details": {"id": 1}},
        }

    def test_not_found_error(self, api_client):
        response = api_client.get("/missing/")

        assert response.status_code == 404
        assert response.json()["error"]["code"] == "not_found"

    def test_unexpected_exception_does_not_leak_details(self, api_client):
        response = api_client.get("/boom/")

        assert response.status_code == 500
        assert response.json() == {
            "success": False,
            "error": {"code": "server_error", "message": "An unexpected error occurred."},
        }
        assert "secret internal detail" not in response.content.decode()


@pytest.mark.django_db
def test_unknown_url_returns_json_404(client):
    response = client.get("/api/v1/does-not-exist/")

    assert response.status_code == 404
    assert response["Content-Type"] == "application/json"
    assert response.json()["error"]["code"] == "not_found"
