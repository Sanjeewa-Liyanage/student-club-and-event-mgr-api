from __future__ import annotations

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from modules.clubs.models import Club, ClubCategory, ClubStatus
from shared.exceptions import NotFoundError, PermissionDeniedError, ValidationFailedError

COORDINATOR_EDITABLE_FIELDS = {"description", "logo"}


def _check_unique_name(name: str, *, exclude_id: int | None = None) -> None:
    queryset = Club.objects.filter(name__iexact=name)
    if exclude_id is not None:
        queryset = queryset.exclude(pk=exclude_id)
    if queryset.exists():
        raise ValidationFailedError(details={"name": ["A club with this name already exists."]})


def _get_valid_coordinator(coordinator_id: int | None):
    if coordinator_id is None:
        return None
    user = get_user_model().objects.filter(pk=coordinator_id).first()
    if user is None:
        raise ValidationFailedError(details={"coordinator": ["User not found."]})
    if not user.is_coordinator():
        raise ValidationFailedError(
            details={"coordinator": ["Assigned user must have the COORDINATOR role."]}
        )
    return user


def _has_dependent_records(club: Club) -> bool:
    for relation in club._meta.get_fields(include_hidden=True):
        if not relation.auto_created or relation.concrete or relation.many_to_many:
            continue
        model = relation.related_model
        if model._meta.label_lower == "clubs.announcement":
            continue
        if model._base_manager.filter(**{relation.field.name: club}).exists():
            return True
    return False


@transaction.atomic
def create_club(
    *,
    actor,
    name: str,
    category: ClubCategory,
    description: str = "",
    coordinator_id: int | None = None,
    established_date=None,
    logo=None,
) -> Club:
    if not actor.is_admin():
        raise PermissionDeniedError()
    _check_unique_name(name)
    coordinator = _get_valid_coordinator(coordinator_id)
    try:
        return Club.objects.create(
            name=name,
            category=category,
            description=description,
            coordinator=coordinator,
            established_date=established_date,
            logo=logo or "",
            status=ClubStatus.ACTIVE,
        )
    except IntegrityError as exc:
        raise ValidationFailedError(
            details={"name": ["A club with this name already exists."]}
        ) from exc


@transaction.atomic
def update_club(*, actor, club: Club, changes: dict) -> Club:
    if actor.is_admin():
        if "name" in changes:
            _check_unique_name(changes["name"], exclude_id=club.pk)
        if "coordinator_id" in changes:
            changes = dict(changes)
            changes["coordinator"] = _get_valid_coordinator(changes.pop("coordinator_id"))
    elif club.is_managed_by(actor):
        disallowed = set(changes) - COORDINATOR_EDITABLE_FIELDS
        if disallowed:
            raise PermissionDeniedError("Coordinators can only update description and logo.")
    else:
        raise PermissionDeniedError()
    if not changes:
        return club
    for field, value in changes.items():
        setattr(club, field, value)
    try:
        club.save(update_fields=list(changes))
    except IntegrityError as exc:
        raise ValidationFailedError(
            details={"name": ["A club with this name already exists."]}
        ) from exc
    return club


@transaction.atomic
def delete_club(*, actor, club_id: int) -> Club | None:
    if not actor.is_admin():
        raise PermissionDeniedError()
    club = Club.objects.select_for_update().filter(pk=club_id).first()
    if club is None:
        raise NotFoundError("Club not found.")
    if _has_dependent_records(club):
        club.deactivate()
        return club
    club.delete()
    return None
