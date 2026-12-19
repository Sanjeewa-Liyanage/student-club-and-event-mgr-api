"""Google Identity Services. Never link a local account by email alone."""

import secrets
from functools import partial

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from google.auth import exceptions
from google.auth.transport.requests import Request
from google.oauth2 import id_token

from modules.authentication.models import User
from modules.authentication.services.user_service import create_account
from shared.enums import ErrorCode
from shared.exceptions import ApplicationError, AuthenticationFailedError, ConflictError


class GoogleUnavailableError(ApplicationError):
    status_code = 503
    code = ErrorCode.SERVER_ERROR
    default_message = "Google sign-in is currently unavailable."


def verify_google(credential):
    if not settings.GOOGLE_CLIENT_ID:
        raise GoogleUnavailableError()
    try:
        claims = id_token.verify_oauth2_token(
            credential, partial(Request(), timeout=4), audience=settings.GOOGLE_CLIENT_ID
        )
        email = claims["email"].strip()
        validate_email(email)
        subject = claims["sub"]
        if (
            not isinstance(subject, str)
            or not subject
            or len(subject) > 255
            or len(email) > 254
            or claims.get("email_verified") is not True
        ):
            raise ValueError
    except exceptions.TransportError as exc:
        raise GoogleUnavailableError() from exc
    except (
        exceptions.GoogleAuthError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        ValidationError,
    ) as exc:
        raise AuthenticationFailedError("Google sign-in failed. Try again.") from exc
    if not (email.lower().endswith("@gmail.com") or claims.get("hd")):
        raise AuthenticationFailedError(
            "Use Gmail or Google Workspace, or register with a password."
        )
    return subject, email, str(claims.get("name") or "")[:255]


@transaction.atomic
def google_account(*, subject, email, profile):
    user = User.objects.select_for_update().filter(google_sub=subject).first()
    if user:
        if (
            user.google_sub != subject
            or user.email.casefold() != email.casefold()
            or not user.is_active
        ):
            raise AuthenticationFailedError("Google sign-in is unavailable for this account.")
        return user
    if User.objects.filter(email__iexact=email).exists():
        raise ConflictError("This email already has an account. Use your original sign-in method.")
    if profile is None:
        return None
    try:
        user = create_account(
            username="student_" + secrets.token_hex(8),
            email=email,
            role=User.Role.STUDENT,
            password=None,
            profile=profile,
        )
        user.google_sub = subject
        user.save(update_fields=["google_sub"])
    except IntegrityError as exc:
        raise ConflictError("Account or registration number already exists.") from exc
    return user
