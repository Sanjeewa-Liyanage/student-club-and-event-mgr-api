from django.conf import settings
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from modules.authentication.serializers.request import (
    ForgotPasswordSerializer,
    ResetPasswordSerializer,
    VerifyOTPSerializer,
)
from modules.authentication.serializers.response import ResetTokenSerializer
from modules.authentication.services.password_reset import request_reset, reset_password, verify_otp
from shared.exceptions import ValidationFailedError
from shared.responses import error_payload, success_response
from shared.responses.schema import error_response, success_envelope


class ForgotPasswordView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "forgot_password"

    @extend_schema(
        tags=["Authentication"],
        summary="Request a password reset code by email",
        request=ForgotPasswordSerializer,
        responses={
            200: OpenApiResponse(description="Request received."),
            400: error_response("Invalid email."),
            429: error_response("Too many requests."),
            503: error_response("Email not configured."),
        },
    )
    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not settings.EMAIL_HOST_USER or not settings.EMAIL_HOST_PASSWORD:
            return Response(
                error_payload(
                    code="email_unavailable", message="Password recovery is unavailable."
                ),
                status=503,
            )
        request_reset(**serializer.validated_data)
        return success_response(message="If the account is eligible, a code will arrive by email.")


class VerifyOTPView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "verify_otp"

    @extend_schema(
        tags=["Authentication"],
        summary="Exchange an email code for a single-use five-minute password reset token",
        request=VerifyOTPSerializer,
        responses={
            200: success_envelope(ResetTokenSerializer, name="ResetTokenEnvelope"),
            400: error_response("Invalid or expired code."),
            429: error_response("Too many attempts."),
        },
    )
    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token = verify_otp(**serializer.validated_data)
        if not token:
            raise ValidationFailedError("Invalid or expired code.")
        return success_response({"reset_token": token}, headers={"Cache-Control": "no-store"})


class ResetPasswordView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "reset_password"

    @extend_schema(
        tags=["Authentication"],
        summary="Reset password using a verified reset token",
        request=ResetPasswordSerializer,
        responses={
            200: OpenApiResponse(description="Password reset. Sign in again."),
            400: error_response("Invalid or expired reset token, or invalid password."),
            429: error_response("Too many attempts."),
        },
    )
    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not reset_password(**serializer.validated_data):
            raise ValidationFailedError("Invalid or expired reset token.")
        return success_response(message="Password reset. Sign in again.")
