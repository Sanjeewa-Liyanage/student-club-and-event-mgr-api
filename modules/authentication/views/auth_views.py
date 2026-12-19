"""Authentication endpoints. Views only orchestrate HTTP concerns."""

from __future__ import annotations

from django.db import IntegrityError, transaction
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from modules.authentication.exceptions import InvalidTokenError
from modules.authentication.selectors.user_selector import get_active_user_by_id
from modules.authentication.serializers.request import (
    ChangePasswordSerializer,
    OwnAccountSerializer,
    TokenObtainRequestSerializer,
    TokenRefreshRequestSerializer,
)
from modules.authentication.serializers.response import (
    CurrentUserResponseSerializer,
    TokenPairResponseSerializer,
)
from modules.authentication.services.token_service import obtain_token_pair, refresh_token_pair
from modules.authentication.services.user_service import change_password, update_user
from shared.responses import success_response
from shared.responses.schema import error_response, success_envelope

TAGS = ["Authentication"]


class TokenObtainView(APIView):
    """POST credentials → access & refresh tokens."""

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_login"

    @extend_schema(
        tags=TAGS,
        summary="Log in with username or email to obtain an access/refresh token pair",
        request=TokenObtainRequestSerializer,
        responses={
            200: success_envelope(TokenPairResponseSerializer, name="TokenPairEnvelope"),
            400: error_response("Missing or malformed fields."),
            401: error_response("Invalid credentials or inactive account."),
            429: error_response("Too many login attempts."),
        },
    )
    def post(self, request: Request) -> Response:
        serializer = TokenObtainRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tokens = obtain_token_pair(**serializer.validated_data)
        return success_response(TokenPairResponseSerializer(tokens).data, status=status.HTTP_200_OK)


class TokenRefreshView(APIView):
    """POST refresh token → new access token."""

    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=TAGS,
        summary="Refresh the access token",
        request=TokenRefreshRequestSerializer,
        responses={
            200: success_envelope(TokenPairResponseSerializer, name="TokenRefreshEnvelope"),
            400: error_response("Missing refresh token."),
            401: error_response("Refresh token invalid/expired or account inactive."),
        },
    )
    def post(self, request: Request) -> Response:
        serializer = TokenRefreshRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tokens = refresh_token_pair(**serializer.validated_data)
        return success_response(TokenPairResponseSerializer(tokens).data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_login"

    @extend_schema(
        tags=TAGS,
        summary="Change your password and invalidate existing tokens",
        request=ChangePasswordSerializer,
        responses={
            200: OpenApiResponse(description="Password changed. Sign in again."),
            400: error_response("Incorrect current password or invalid new password."),
            401: error_response("Authentication required."),
        },
    )
    def post(self, request: Request) -> Response:
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        change_password(user=request.user, new_password=serializer.validated_data["new_password"])
        return success_response(message="Password changed. Sign in again.")


class CurrentUserView(APIView):
    """Read or update the signed-in account."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=TAGS,
        summary="Get the authenticated user's profile",
        responses={
            200: success_envelope(CurrentUserResponseSerializer, name="CurrentUserEnvelope"),
            401: error_response("Missing, invalid or expired access token."),
        },
    )
    def get(self, request: Request) -> Response:
        user = get_active_user_by_id(request.user.pk)
        if user is None:
            raise InvalidTokenError()
        return success_response(CurrentUserResponseSerializer(user).data)

    @extend_schema(
        tags=TAGS,
        summary="Update your own account details",
        request=OwnAccountSerializer,
        responses={
            200: success_envelope(CurrentUserResponseSerializer, name="CurrentUserEnvelope"),
        },
    )
    def patch(self, request: Request) -> Response:
        serializer = OwnAccountSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                user = update_user(user=request.user, changes=serializer.validated_data)
        except IntegrityError as exc:
            raise serializers.ValidationError("Username or email already in use.") from exc
        return success_response(CurrentUserResponseSerializer(user).data)
