"""Public contract tests: other modules rely on these signatures and return types."""

import dataclasses

import pytest
from django.db import models

from modules.authentication.api import contracts
from modules.authentication.api.dto import UserDTO

pytestmark = pytest.mark.django_db


def test_get_user_returns_immutable_dto_not_orm_instance(user):
    dto = contracts.get_user(user.pk)

    assert isinstance(dto, UserDTO)
    assert not isinstance(dto, models.Model)
    assert dto == UserDTO(
        id=user.pk,
        username="alice",
        email="alice@example.com",
        first_name="Alice",
        last_name="",
        is_active=True,
    )
    with pytest.raises(dataclasses.FrozenInstanceError):
        dto.username = "mallory"  # type: ignore[misc]


def test_get_user_returns_none_for_unknown_id():
    assert contracts.get_user(999_999) is None


def test_user_exists(user):
    assert contracts.user_exists(user.pk) is True
    assert contracts.user_exists(999_999) is False


def test_contract_exports_are_explicit():
    assert set(contracts.__all__) == {"get_user", "user_exists"}
