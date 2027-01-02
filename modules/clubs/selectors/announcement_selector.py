from __future__ import annotations

from django.db.models import QuerySet

from modules.clubs.models import Announcement


def list_announcements(*, club_id: int | None = None) -> QuerySet[Announcement]:
    announcements = Announcement.objects.select_related("club", "published_by").order_by(
        "-created_at"
    )
    if club_id is not None:
        announcements = announcements.filter(club_id=club_id)
    return announcements


def get_announcement_by_id(announcement_id: int) -> Announcement | None:
    return (
        Announcement.objects.select_related("club", "published_by")
        .filter(pk=announcement_id)
        .first()
    )
