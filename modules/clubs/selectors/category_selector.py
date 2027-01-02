from __future__ import annotations

from django.db.models import QuerySet

from modules.clubs.models import ClubCategory


def list_categories() -> QuerySet[ClubCategory]:
    return ClubCategory.objects.order_by("name")


def get_category_by_id(category_id: int) -> ClubCategory | None:
    return ClubCategory.objects.filter(pk=category_id).first()
