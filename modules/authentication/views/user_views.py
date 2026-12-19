"""Registration and admin-only user management endpoints."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import generics, status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from modules.authentication.models import User
from modules.authentication.permissions import IsAdmin
from modules.authentication.selectors.user_selector import get_user_by_id, list_users
from modules.authentication.serializers.request import (
    AdminUserCreateRequestSerializer,
    AdminUserUpdateRequestSerializer,
    RegistrationRequestSerializer,
    UserListQuerySerializer,
)
from modules.authentication.serializers.response import UserManagementResponseSerializer
from modules.authentication.services.user_service import (
    create_account,
    delete_user,
    register_user,
    update_user,
)
from shared.responses import success_response
from shared.responses.schema import error_response, success_envelope

TAGS = ["User management"]


class UserRegistrationView(APIView):
    """Allow a visitor to create a regular user account."""

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_register"

    @extend_schema(
        tags=TAGS,
        summary="Register a user account",
        request=RegistrationRequestSerializer,
        responses={
            201: success_envelope(UserManagementResponseSerializer, name="RegisteredUserEnvelope"),
            400: error_response("Invalid registration data."),
            429: error_response("Too many registration attempts."),
        },
    )
    def post(self, request: Request) -> Response:
        serializer = RegistrationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_data = dict(serializer.validated_data)
        user_data.pop("password_confirm")
        user = register_user(**user_data)

        return success_response(
            UserManagementResponseSerializer(user).data,
            status=status.HTTP_201_CREATED,
            message="Account created.",
        )


@extend_schema_view(
    get=extend_schema(
        tags=TAGS, summary="List users (admin only)", parameters=[UserListQuerySerializer]
    ),
)
class UserListView(generics.ListAPIView):
    """List users using the project's configured pagination."""

    permission_classes = [IsAdmin]
    serializer_class = UserManagementResponseSerializer

    def get_queryset(self):
        query = UserListQuerySerializer(data=self.request.query_params.dict())
        query.is_valid(raise_exception=True)
        return list_users(**query.validated_data)

    @extend_schema(
        tags=TAGS,
        summary="Create an account (admin only)",
        request=AdminUserCreateRequestSerializer,
        responses={
            201: success_envelope(UserManagementResponseSerializer, name="CreatedUserEnvelope"),
            400: error_response("Invalid account data."),
        },
    )
    def post(self, request: Request) -> Response:
        serializer = AdminUserCreateRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        fields = dict(serializer.validated_data)
        fields.pop("password_confirm")
        user = create_account(**fields)
        return success_response(
            UserManagementResponseSerializer(user).data,
            status=status.HTTP_201_CREATED,
            message="Account created.",
        )


class UserDetailView(APIView):
    """Read, update, or delete one user (admin only)."""

    permission_classes = [IsAdmin]

    def get_object(self, user_id: int) -> User:
        user = get_user_by_id(user_id)
        if user is None:
            raise NotFound("User not found.")
        return user

    @extend_schema(
        tags=TAGS,
        summary="Get a user (admin only)",
        responses={
            200: success_envelope(UserManagementResponseSerializer, name="ManagedUserEnvelope"),
            404: error_response("User not found."),
        },
    )
    def get(self, request: Request, user_id: int) -> Response:
        user = self.get_object(user_id)
        return success_response(UserManagementResponseSerializer(user).data)

    @extend_schema(
        tags=TAGS,
        summary="Update a user (admin only)",
        request=AdminUserUpdateRequestSerializer,
        responses={
            200: success_envelope(UserManagementResponseSerializer, name="UpdatedUserEnvelope"),
            400: error_response("Invalid update data."),
            404: error_response("User not found."),
        },
    )
    def patch(self, request: Request, user_id: int) -> Response:
        if request.user.pk == user_id:
            raise PermissionDenied("Use your account settings to edit your own details.")
        user = self.get_object(user_id)
        serializer = AdminUserUpdateRequestSerializer(
            user,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)

        user = update_user(user=user, changes=serializer.validated_data)
        return success_response(UserManagementResponseSerializer(user).data)

    @extend_schema(
        tags=TAGS,
        summary="Delete a user or deactivate when dependent records exist",
        responses={
            200: success_envelope(UserManagementResponseSerializer, name="DeactivatedUserEnvelope"),
            204: None,
            403: error_response("Admin access required. Self-deletion is disallowed."),
            404: error_response("User not found."),
        },
    )
    def delete(self, request: Request, user_id: int) -> Response:
        user = delete_user(actor=request.user, user_id=user_id)
        if user is None:
            return Response(status=status.HTTP_204_NO_CONTENT)
        return success_response(
            UserManagementResponseSerializer(user).data,
            message="User deactivated because dependent records exist.",
        )
