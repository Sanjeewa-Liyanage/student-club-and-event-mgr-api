from __future__ import annotations

from django.db import transaction

from modules.clubs.models import Announcement, Club
from shared.exceptions import PermissionDeniedError


@transaction.atomic
def create_announcement(
    *,
    actor,
    club: Club,
    title: str,
    content: str,
) -> Announcement:
    if not club.is_managed_by(actor):
        raise PermissionDeniedError()
    return Announcement.objects.create(
        club=club,
        title=title,
        content=content,
        published_by=actor,
    )


@transaction.atomic
def update_announcement(
    *,
    actor,
    announcement: Announcement,
    changes: dict,
) -> Announcement:
    if not announcement.club.is_managed_by(actor):
        raise PermissionDeniedError()
    if not changes:
        return announcement
    for field, value in changes.items():
        setattr(announcement, field, value)
    announcement.save(update_fields=list(changes))
    return announcement


def delete_announcement(*, actor, announcement: Announcement) -> None:
    if not announcement.club.is_managed_by(actor):
        raise PermissionDeniedError()
    announcement.delete()
