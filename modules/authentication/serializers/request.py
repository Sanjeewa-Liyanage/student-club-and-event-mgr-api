"""Input validation for authentication endpoints."""

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from modules.authentication.models import User


class RegistrationRequestSerializer(serializers.Serializer):
    """Fields accepted when a user creates an account."""

    username = serializers.CharField(
        max_length=150,
        trim_whitespace=True,
        validators=[UniqueValidator(queryset=User.objects.all())],
    )
    email = serializers.EmailField()
    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)
    password_confirm = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({"password_confirm": "Passwords do not match."})

        user = User(
            username=attrs["username"],
            email=attrs["email"],
            first_name=attrs.get("first_name", ""),
            last_name=attrs.get("last_name", ""),
        )
        try:
            validate_password(attrs["password"], user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": exc.messages}) from exc

        return attrs


class AdminUserUpdateRequestSerializer(serializers.ModelSerializer):
    """Fields staff can change; superuser status is intentionally excluded."""

    class Meta:
        model = User
        fields = ("email", "first_name", "last_name", "is_active", "is_staff")

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("Provide at least one field to update.")
        return attrs


class TokenObtainRequestSerializer(serializers.Serializer):
    """Credentials submitted to obtain a token pair."""

    username = serializers.CharField(max_length=150, trim_whitespace=True)
    password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)


class TokenRefreshRequestSerializer(serializers.Serializer):
    """Refresh token submitted to obtain a new access token."""

    refresh = serializers.CharField()
