from __future__ import annotations

from django.contrib.auth import get_user_model

from modules.clubs.api.dto import ClubDTO
from modules.clubs.models import Club


def _to_dto(club: Club) -> ClubDTO:
    return ClubDTO(
        id=club.pk,
        name=club.name,
        description=club.description,
        category_id=club.category_id,
        coordinator_id=club.coordinator_id,
        established_date=club.established_date,
        logo_url=club.logo.url if club.logo else "",
        status=club.status,
    )


def get_club(club_id: int) -> ClubDTO | None:
    club = Club.objects.filter(pk=club_id).first()
    return _to_dto(club) if club is not None else None


def club_exists(club_id: int) -> bool:
    return Club.objects.filter(pk=club_id).exists()


def is_club_managed_by(club_id: int, user_id: int) -> bool:
    club = Club.objects.filter(pk=club_id).first()
    if club is None:
        return False
    user = get_user_model().objects.filter(pk=user_id, is_active=True).first()
    return club.is_managed_by(user)


__all__ = ["club_exists", "get_club", "is_club_managed_by"]
