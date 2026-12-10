"""Base application exceptions.

Services raise these (or module-specific subclasses). The central DRF exception
handler converts them into the standard error envelope, so services never need
to know about HTTP responses.
"""

from __future__ import annotations

from typing import Any

from shared.enums import ErrorCode


class ApplicationError(Exception):
    """Base class for expected, client-facing business errors."""

    status_code: int = 400
    code: ErrorCode = ErrorCode.BAD_REQUEST
    default_message: str = "The request could not be processed."

    def __init__(self, message: str | None = None, *, details: Any = None) -> None:
        self.message = message or self.default_message
        self.details = details
        super().__init__(self.message)


class ValidationFailedError(ApplicationError):
    """A business rule rejected otherwise well-formed input."""

    status_code = 400
    code = ErrorCode.VALIDATION_ERROR
    default_message = "Validation failed."


class AuthenticationFailedError(ApplicationError):
    """Credentials or tokens were rejected."""

    status_code = 401
    code = ErrorCode.AUTHENTICATION_FAILED
    default_message = "Authentication failed."


class PermissionDeniedError(ApplicationError):
    """The caller is authenticated but not allowed to perform the operation."""

    status_code = 403
    code = ErrorCode.PERMISSION_DENIED
    default_message = "You do not have permission to perform this action."


class NotFoundError(ApplicationError):
    """The requested resource does not exist (or is not visible to the caller)."""

    status_code = 404
    code = ErrorCode.NOT_FOUND
    default_message = "The requested resource was not found."


class ConflictError(ApplicationError):
    """The operation conflicts with the current state of a resource."""

    status_code = 409
    code = ErrorCode.CONFLICT
    default_message = "The request conflicts with the current state of the resource."


__all__ = [
    "ApplicationError",
    "AuthenticationFailedError",
    "ConflictError",
    "NotFoundError",
    "PermissionDeniedError",
    "ValidationFailedError",
]
