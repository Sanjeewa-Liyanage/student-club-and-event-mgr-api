"""Input validation for authentication endpoints."""

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from modules.authentication.models import StudentProfile, User


class StudentProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentProfile
        fields = (
            "registration_number",
            "full_name",
            "faculty",
            "degree_programme",
            "academic_year",
            "phone_number",
        )


class ProfileSerializer(StudentProfileSerializer):
    user_id = serializers.IntegerField(read_only=True)

    class Meta(StudentProfileSerializer.Meta):
        fields = ("id", "user_id", *StudentProfileSerializer.Meta.fields)

    def validate(self, attrs):
        writable = {field.field_name for field in self.fields.values() if not field.read_only}
        if not attrs or set(self.initial_data) - writable:
            raise serializers.ValidationError("Provide only editable profile fields.")
        return attrs


class ProfileCreateSerializer(ProfileSerializer):
    user_id = serializers.IntegerField(required=False, min_value=1)


class RegistrationRequestSerializer(serializers.Serializer):
    """Fields accepted when a user creates an account."""

    username = serializers.CharField(
        max_length=150,
        trim_whitespace=True,
        validators=[UniqueValidator(queryset=User.objects.all())],
    )
    email = serializers.EmailField(
        validators=[UniqueValidator(queryset=User.objects.all(), lookup="iexact")]
    )
    profile = StudentProfileSerializer()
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


class AdminUserCreateRequestSerializer(RegistrationRequestSerializer):
    role = serializers.ChoiceField(choices=User.Role.choices)
    profile = StudentProfileSerializer(required=False)
    is_active = serializers.BooleanField(default=True)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if attrs["role"] == User.Role.STUDENT:
            if "profile" not in attrs:
                raise serializers.ValidationError({"profile": "A student profile is required."})
        elif "profile" in attrs:
            raise serializers.ValidationError({"profile": "Only students can have a new profile."})
        return attrs


class UserListQuerySerializer(serializers.Serializer):
    search = serializers.CharField(required=False, allow_blank=True, max_length=255)
    role = serializers.ChoiceField(choices=User.Role.choices, required=False)
    is_active = serializers.BooleanField(required=False)


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)
    new_password_confirm = serializers.CharField(
        max_length=128, write_only=True, trim_whitespace=False, required=False
    )

    def validate(self, attrs):
        user = self.context["request"].user
        if not user.check_password(attrs["old_password"]):
            raise serializers.ValidationError({"old_password": "Incorrect current password."})
        password = attrs["new_password"]
        if attrs.get("new_password_confirm", password) != password:
            raise serializers.ValidationError({"new_password_confirm": "Passwords do not match."})
        if attrs["old_password"] == password:
            raise serializers.ValidationError({"new_password": "Choose a different password."})
        try:
            validate_password(password, user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"new_password": exc.messages}) from exc
        return attrs


class AdminUserUpdateRequestSerializer(serializers.ModelSerializer):
    """Fields application admins can change."""

    email = serializers.EmailField(
        validators=[UniqueValidator(queryset=User.objects.all(), lookup="iexact")]
    )

    class Meta:
        model = User
        fields = ("email", "first_name", "last_name", "is_active", "is_staff", "role")

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError("Provide at least one field to update.")
        return attrs


class OwnAccountSerializer(serializers.ModelSerializer):
    current_password = serializers.CharField(
        required=False, write_only=True, trim_whitespace=False, max_length=128
    )
    username = serializers.CharField(
        max_length=150,
        validators=[
            *User._meta.get_field("username").validators,
            UniqueValidator(queryset=User.objects.all(), lookup="iexact"),
        ],
    )
    email = serializers.EmailField(
        max_length=254, validators=[UniqueValidator(queryset=User.objects.all(), lookup="iexact")]
    )

    class Meta:
        model = User
        fields = ("username", "email", "current_password")

    def validate_username(self, value):
        if "@" in value:
            raise serializers.ValidationError("Use a username without @.")
        return value

    def validate(self, attrs):
        password = attrs.pop("current_password", None)
        if not attrs or set(self.initial_data) - set(self.fields):
            raise serializers.ValidationError("Only username and email can be edited.")
        if "email" in attrs and attrs["email"] != self.instance.email:
            if self.instance.google_sub or not self.instance.has_usable_password():
                raise serializers.ValidationError(
                    {"email": "Your sign-in provider controls this email."}
                )
            if not password or not self.instance.check_password(password):
                raise serializers.ValidationError(
                    {"current_password": "Check your current password."}
                )
        return attrs


class TokenObtainRequestSerializer(serializers.Serializer):
    """Credentials submitted to obtain a token pair."""

    username = serializers.CharField(
        max_length=254, required=False, help_text="Username or email. Omit if sending email."
    )
    email = serializers.EmailField(
        max_length=254, required=False, help_text="Use instead of username."
    )
    password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        if ("username" in attrs) == ("email" in attrs):
            raise serializers.ValidationError("Provide either username or email.")
        return attrs


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)


class VerifyOTPSerializer(ForgotPasswordSerializer):
    otp = serializers.RegexField(r"\A[0-9]{6}\Z", write_only=True)


class ResetPasswordSerializer(ForgotPasswordSerializer):
    reset_token = serializers.RegexField(r"\A[A-Za-z0-9_-]{43}\Z", write_only=True)
    new_password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)
    new_password_confirm = serializers.CharField(
        max_length=128, write_only=True, trim_whitespace=False
    )

    def validate(self, attrs):
        if attrs["new_password"] != attrs.pop("new_password_confirm"):
            raise serializers.ValidationError({"new_password_confirm": "Passwords do not match."})
        return attrs


class TokenRefreshRequestSerializer(serializers.Serializer):
    """Refresh token submitted to obtain a new access token."""

    refresh = serializers.CharField()
