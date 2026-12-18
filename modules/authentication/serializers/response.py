"""Output representations for authentication endpoints."""

from rest_framework import serializers

from modules.authentication.models import User
from modules.authentication.serializers.request import StudentProfileSerializer


class TokenPairResponseSerializer(serializers.Serializer):
    """Serialises a `TokenPair`."""

    access = serializers.CharField()
    refresh = serializers.CharField()


class _UserResponseSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    def get_full_name(self, obj: User) -> str:
        profile = getattr(obj, "profile", None)
        return profile.full_name if profile else obj.get_full_name()


class CurrentUserResponseSerializer(_UserResponseSerializer):
    """Public profile of the authenticated user."""

    profile = StudentProfileSerializer(read_only=True, allow_null=True)

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "role",
            "profile",
            "email",
            "full_name",
            "first_name",
            "last_name",
            "date_joined",
        )
        read_only_fields = fields


class UserManagementResponseSerializer(_UserResponseSerializer):
    """User fields returned by registration and staff management endpoints."""

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "role",
            "email",
            "full_name",
            "first_name",
            "last_name",
            "is_active",
            "is_staff",
            "date_joined",
            "last_login",
        )
        read_only_fields = fields
