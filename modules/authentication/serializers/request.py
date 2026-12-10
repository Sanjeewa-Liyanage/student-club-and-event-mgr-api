"""Input validation for authentication endpoints."""

from rest_framework import serializers


class TokenObtainRequestSerializer(serializers.Serializer):
    """Credentials submitted to obtain a token pair."""

    username = serializers.CharField(max_length=150, trim_whitespace=True)
    password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)


class TokenRefreshRequestSerializer(serializers.Serializer):
    """Refresh token submitted to obtain a new access token."""

    refresh = serializers.CharField()
