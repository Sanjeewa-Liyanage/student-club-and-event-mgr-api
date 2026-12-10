"""OpenAPI schema helpers describing the standard response envelope.

Used only for documentation (`@extend_schema`); runtime responses are built
by `shared.responses.success_response` and the central exception handler.
"""

from __future__ import annotations

from drf_spectacular.utils import OpenApiResponse, inline_serializer
from rest_framework import serializers


class ErrorDetailSerializer(serializers.Serializer):
    """`error` object of an error response."""

    code = serializers.CharField(help_text="Machine-readable code from shared.enums.ErrorCode.")
    message = serializers.CharField(help_text="Human-readable summary.")
    details = serializers.JSONField(
        required=False, help_text="Field-level validation errors or extra context."
    )


class ErrorEnvelopeSerializer(serializers.Serializer):
    """Standard error envelope: `{"success": false, "error": {...}}`."""

    success = serializers.BooleanField(default=False)
    error = ErrorDetailSerializer()


def success_envelope(
    data_serializer: type[serializers.Serializer], *, name: str
) -> serializers.Serializer:
    """Schema for `{"success": true, "data": <data_serializer>, "message"?: str}`."""
    return inline_serializer(
        name=name,
        fields={
            "success": serializers.BooleanField(default=True),
            "data": data_serializer(),
            "message": serializers.CharField(required=False),
        },
    )


def error_response(description: str) -> OpenApiResponse:
    """An `OpenApiResponse` using the standard error envelope."""
    return OpenApiResponse(response=ErrorEnvelopeSerializer, description=description)


__all__ = ["ErrorEnvelopeSerializer", "error_response", "success_envelope"]
