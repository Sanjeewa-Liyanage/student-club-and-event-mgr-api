"""Standard JSON response envelope.

Success::

    {"success": true, "data": <payload>, "message": "optional"}

Error::

    {"success": false, "error": {"code": "...", "message": "...", "details": ...}}
"""

from __future__ import annotations

from typing import Any

from rest_framework import status as http_status
from rest_framework.response import Response


def success_payload(data: Any = None, *, message: str | None = None) -> dict[str, Any]:
    """Build the body of a successful response."""
    payload: dict[str, Any] = {"success": True, "data": data}
    if message:
        payload["message"] = message
    return payload


def error_payload(*, code: str, message: str, details: Any = None) -> dict[str, Any]:
    """Build the body of an error response."""
    error: dict[str, Any] = {"code": code, "message": message}
    if details is not None:
        error["details"] = details
    return {"success": False, "error": error}


def success_response(
    data: Any = None,
    *,
    message: str | None = None,
    status: int = http_status.HTTP_200_OK,
    headers: dict[str, str] | None = None,
) -> Response:
    """Return a DRF `Response` wrapped in the success envelope."""
    return Response(success_payload(data, message=message), status=status, headers=headers)


__all__ = ["error_payload", "success_payload", "success_response"]
