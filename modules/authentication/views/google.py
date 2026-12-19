from django.conf import settings
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from modules.authentication.serializers.request import StudentProfileSerializer
from modules.authentication.serializers.response import TokenPairResponseSerializer
from modules.authentication.services.google import google_account, verify_google
from modules.authentication.services.token_service import issue_token_pair
from shared.responses import success_response
from shared.responses.schema import error_response, success_envelope


class GoogleRequestSerializer(serializers.Serializer):
    credential = serializers.CharField(max_length=8192, write_only=True)
    profile = StudentProfileSerializer(required=False)


class GoogleProfileHintSerializer(serializers.Serializer):
    email = serializers.EmailField()
    full_name = serializers.CharField(allow_blank=True)


class GoogleConfigSerializer(serializers.Serializer):
    client_id = serializers.CharField(allow_blank=True)


class GoogleView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]

    @extend_schema(
        tags=["Authentication"],
        responses={200: success_envelope(GoogleConfigSerializer, name="GoogleConfigEnvelope")},
    )
    def get(self, request):
        return success_response({"client_id": settings.GOOGLE_CLIENT_ID})

    def get_throttles(self):
        self.throttle_scope = "auth_login" if self.request.method == "POST" else None
        return super().get_throttles()

    @extend_schema(
        tags=["Authentication"],
        request=GoogleRequestSerializer,
        responses={
            200: success_envelope(TokenPairResponseSerializer, name="GoogleTokens"),
            202: success_envelope(GoogleProfileHintSerializer, name="GoogleProfileRequired"),
            400: error_response("Invalid student details."),
            401: error_response("Google credential or account rejected."),
            409: error_response("Account already exists."),
            429: error_response("Too many attempts."),
            503: error_response("Google sign-in unavailable."),
        },
    )
    def post(self, request):
        serializer = GoogleRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        subject, email, name = verify_google(data["credential"])
        user = google_account(subject=subject, email=email, profile=data.get("profile"))
        headers = {"Cache-Control": "no-store"}
        if user is None:
            return success_response(
                {"email": email, "full_name": name}, status=202, headers=headers
            )
        return success_response(
            TokenPairResponseSerializer(issue_token_pair(user)).data, headers=headers
        )
