"""Centralised DRF exception handler producing the standard error envelope."""

from __future__ import annotations

import logging
from typing import Any

from django.core.exceptions import PermissionDenied
from django.http import Http404
from rest_framework import exceptions as drf_exceptions
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_default_handler

from shared.enums import ErrorCode
from shared.exceptions import ApplicationError
from shared.responses import error_payload

logger = logging.getLogger(__name__)

_DRF_CODE_MAP: dict[type[drf_exceptions.APIException], ErrorCode] = {
    drf_exceptions.ValidationError: ErrorCode.VALIDATION_ERROR,
    drf_exceptions.ParseError: ErrorCode.BAD_REQUEST,
    drf_exceptions.AuthenticationFailed: ErrorCode.AUTHENTICATION_FAILED,
    drf_exceptions.NotAuthenticated: ErrorCode.NOT_AUTHENTICATED,
    drf_exceptions.PermissionDenied: ErrorCode.PERMISSION_DENIED,
    drf_exceptions.NotFound: ErrorCode.NOT_FOUND,
    drf_exceptions.MethodNotAllowed: ErrorCode.METHOD_NOT_ALLOWED,
    drf_exceptions.UnsupportedMediaType: ErrorCode.UNSUPPORTED_MEDIA_TYPE,
    drf_exceptions.Throttled: ErrorCode.THROTTLED,
}


def _error_code_for(exc: drf_exceptions.APIException) -> ErrorCode:
    for exc_type, code in _DRF_CODE_MAP.items():
        if isinstance(exc, exc_type):
            return code
    return ErrorCode.BAD_REQUEST if exc.status_code < 500 else ErrorCode.SERVER_ERROR


def _message_for(exc: drf_exceptions.APIException, code: ErrorCode) -> str:
    if code is ErrorCode.VALIDATION_ERROR:
        return "Invalid input."
    detail = exc.detail
    if isinstance(detail, dict) and "detail" in detail:
        return str(detail["detail"])
    if isinstance(detail, str):
        return detail
    return str(exc.default_detail)


def api_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """Convert any exception raised in a DRF view into the error envelope.

    Unexpected exceptions are logged with a stack trace server-side and returned
    as a generic 500 without internal details.
    """
    if isinstance(exc, ApplicationError):
        return Response(
            error_payload(code=exc.code.value, message=exc.message, details=exc.details),
            status=exc.status_code,
        )

    if isinstance(exc, Http404):
        exc = drf_exceptions.NotFound()
    elif isinstance(exc, PermissionDenied):
        exc = drf_exceptions.PermissionDenied()

    response = drf_default_handler(exc, context)
    if response is not None and isinstance(exc, drf_exceptions.APIException):
        code = _error_code_for(exc)
        details = exc.detail if code is ErrorCode.VALIDATION_ERROR else None
        response.data = error_payload(
            code=code.value, message=_message_for(exc, code), details=details
        )
        return response

    view = context.get("view")
    logger.exception("Unhandled exception in %s", type(view).__name__ if view else "view")
    return Response(
        error_payload(code=ErrorCode.SERVER_ERROR.value, message="An unexpected error occurred."),
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
