"""Output representations for authentication endpoints."""

from rest_framework import serializers

from modules.authentication.models import User


class TokenPairResponseSerializer(serializers.Serializer):
    """Serialises a `TokenPair`."""

    access = serializers.CharField()
    refresh = serializers.CharField()


class CurrentUserResponseSerializer(serializers.ModelSerializer):
    """Public profile of the authenticated user."""

    class Meta:
        model = User
        fields = ("id", "username", "email", "first_name", "last_name", "date_joined")
        read_only_fields = fields
