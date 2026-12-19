"""Student profiles. Scope queries before looking up any profile by ID."""

from django.db import IntegrityError, transaction
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import generics, serializers
from rest_framework.exceptions import PermissionDenied

from modules.authentication.models import StudentProfile, User
from modules.authentication.permissions import IsAdmin, IsOwnerOrAdmin, IsStudent
from modules.authentication.serializers.request import ProfileCreateSerializer, ProfileSerializer
from shared.responses import success_response
from shared.responses.schema import success_envelope


def save_profile(serializer, **kwargs):
    try:
        with transaction.atomic():
            return serializer.save(**kwargs)
    except IntegrityError as exc:
        raise serializers.ValidationError(
            {"registration_number": "This registration number or user already has a profile."}
        ) from exc


@extend_schema_view(get=extend_schema(tags=["Profiles"], summary="List student profiles (admin)"))
class ProfileListView(generics.ListAPIView):
    serializer_class = ProfileSerializer
    queryset = StudentProfile.objects.order_by("pk")

    def get_permissions(self):
        if self.request.method == "POST":
            return [(IsAdmin | IsStudent)()]
        return [IsAdmin()]

    @extend_schema(
        tags=["Profiles"],
        request=ProfileCreateSerializer,
        responses={201: success_envelope(ProfileSerializer, name="CreatedProfileEnvelope")},
    )
    @transaction.atomic
    def post(self, request):
        serializer = ProfileCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        owner_id = serializer.validated_data.pop("user_id", None)
        if request.user.is_admin():
            if owner_id is None:
                raise serializers.ValidationError({"user_id": "Select a student."})
        else:
            if owner_id is not None and owner_id != request.user.pk:
                raise PermissionDenied()
            owner_id = request.user.pk
        owner = User.objects.select_for_update().filter(pk=owner_id, role=User.Role.STUDENT).first()
        if not owner or StudentProfile.objects.filter(user=owner).exists():
            raise serializers.ValidationError({"user_id": "Select a student without a profile."})
        profile = save_profile(serializer, user=owner)
        return success_response(ProfileSerializer(profile).data, status=201)


@extend_schema_view(
    get=extend_schema(
        tags=["Profiles"],
        responses={200: success_envelope(ProfileSerializer, name="ProfileEnvelope")},
    )
)
class ProfileDetailView(generics.GenericAPIView):
    serializer_class = ProfileSerializer
    permission_classes = [IsAdmin | IsStudent, IsOwnerOrAdmin]

    def get_queryset(self):
        profiles = StudentProfile.objects.all()
        if self.request.method in ("PATCH", "DELETE"):
            profiles = profiles.select_for_update()
        if self.request.user.is_admin():
            return profiles
        return profiles.filter(user=self.request.user)

    def get(self, request, pk):
        return success_response(self.get_serializer(self.get_object()).data)

    @extend_schema(
        tags=["Profiles"],
        responses={200: success_envelope(ProfileSerializer, name="UpdatedProfileEnvelope")},
    )
    @transaction.atomic
    def patch(self, request, pk):
        serializer = self.get_serializer(self.get_object(), data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        save_profile(serializer)
        return success_response(serializer.data)

    @extend_schema(
        tags=["Profiles"], responses={200: OpenApiResponse(description="Profile deleted.")}
    )
    @transaction.atomic
    def delete(self, request, pk):
        if not request.user.is_admin():
            raise PermissionDenied()
        profile = self.get_object()
        if profile.user_id == request.user.pk:
            raise PermissionDenied()
        profile.delete()
        return success_response(message="Profile deleted.")
