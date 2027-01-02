from __future__ import annotations

from django.db.models import IntegerField, QuerySet, Value

from modules.clubs.models import Club, ClubStatus


def list_clubs(
    *,
    user,
    search: str = "",
    category_id: int | None = None,
    status: str | None = None,
) -> QuerySet[Club]:
    clubs = (
        Club.objects.select_related("category", "coordinator")
        .annotate(
            member_count=Value(0, output_field=IntegerField()),
            upcoming_event_count=Value(0, output_field=IntegerField()),
        )
        .order_by("name")
    )
    if user.is_student():
        clubs = clubs.filter(status=ClubStatus.ACTIVE)
    elif status:
        clubs = clubs.filter(status=status)
    if search:
        clubs = clubs.filter(name__icontains=search)
    if category_id is not None:
        clubs = clubs.filter(category_id=category_id)
    return clubs


def get_club_by_id(*, club_id: int, user) -> Club | None:
    return list_clubs(user=user).filter(pk=club_id).first()
