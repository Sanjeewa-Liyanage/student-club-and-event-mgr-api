from __future__ import annotations

from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from modules.clubs.models import ClubCategory
from shared.exceptions import PermissionDeniedError, ValidationFailedError


def _check_unique_name(name: str, *, exclude_id: int | None = None) -> None:
    queryset = ClubCategory.objects.filter(name__iexact=name)
    if exclude_id is not None:
        queryset = queryset.exclude(pk=exclude_id)
    if queryset.exists():
        raise ValidationFailedError(details={"name": ["A category with this name already exists."]})


@transaction.atomic
def create_category(*, actor, name: str, description: str = "") -> ClubCategory:
    if not actor.is_admin():
        raise PermissionDeniedError()
    _check_unique_name(name)
    try:
        return ClubCategory.objects.create(name=name, description=description)
    except IntegrityError as exc:
        raise ValidationFailedError(
            details={"name": ["A category with this name already exists."]}
        ) from exc


@transaction.atomic
def update_category(*, actor, category: ClubCategory, changes: dict) -> ClubCategory:
    if not actor.is_admin():
        raise PermissionDeniedError()
    if "name" in changes:
        _check_unique_name(changes["name"], exclude_id=category.pk)
    if not changes:
        return category
    for field, value in changes.items():
        setattr(category, field, value)
    try:
        category.save(update_fields=list(changes))
    except IntegrityError as exc:
        raise ValidationFailedError(
            details={"name": ["A category with this name already exists."]}
        ) from exc
    return category


def delete_category(*, actor, category: ClubCategory) -> None:
    if not actor.is_admin():
        raise PermissionDeniedError()
    try:
        category.delete()
    except ProtectedError as exc:
        raise ValidationFailedError("Category is in use.") from exc
