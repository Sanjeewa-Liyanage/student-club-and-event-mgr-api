"""Liveness/readiness endpoint and JSON fallbacks for non-DRF errors."""

from __future__ import annotations

from django.http import HttpRequest, JsonResponse
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from infrastructure.database.health import is_database_available
from shared.enums import ErrorCode
from shared.responses import error_payload, success_payload

_HEALTH_DATA = inline_serializer(
    name="HealthData",
    fields={
        "status": serializers.ChoiceField(choices=["ok", "degraded"]),
        "checks": inline_serializer(
            name="HealthChecks",
            fields={"database": serializers.ChoiceField(choices=["ok", "unavailable"])},
        ),
    },
)
_HEALTH_ENVELOPE = inline_serializer(
    name="HealthEnvelope",
    fields={"success": serializers.BooleanField(), "data": _HEALTH_DATA},
)


class HealthCheckView(APIView):
    """Public health check. Returns 503 when the database is unreachable."""

    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Health"],
        summary="Service health check",
        responses={
            200: OpenApiResponse(_HEALTH_ENVELOPE, description="Service and database are up."),
            503: OpenApiResponse(_HEALTH_ENVELOPE, description="Database is unreachable."),
        },
    )
    def get(self, request: Request) -> Response:
        database_ok = is_database_available()
        data = {
            "status": "ok" if database_ok else "degraded",
            "checks": {"database": "ok" if database_ok else "unavailable"},
        }
        return Response(
            success_payload(data) if database_ok else {"success": False, "data": data},
            status=status.HTTP_200_OK if database_ok else status.HTTP_503_SERVICE_UNAVAILABLE,
        )


def json_not_found(request: HttpRequest, exception: Exception | None = None) -> JsonResponse:
    """JSON 404 for URLs that match no route."""
    return JsonResponse(
        error_payload(
            code=ErrorCode.NOT_FOUND.value, message="The requested resource was not found."
        ),
        status=404,
    )


def json_server_error(request: HttpRequest) -> JsonResponse:
    """JSON 500 for errors raised outside DRF views."""
    return JsonResponse(
        error_payload(code=ErrorCode.SERVER_ERROR.value, message="An unexpected error occurred."),
        status=500,
    )
