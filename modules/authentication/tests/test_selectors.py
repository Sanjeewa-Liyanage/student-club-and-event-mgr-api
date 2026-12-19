import pytest

from modules.authentication.selectors import user_selector

pytestmark = pytest.mark.django_db


def test_get_user_by_id_returns_user_or_none(user):
    assert user_selector.get_user_by_id(user.pk) == user
    assert user_selector.get_user_by_id(999_999) is None


def test_get_active_user_by_id_excludes_inactive(user_factory):
    inactive = user_factory(is_active=False)

    assert user_selector.get_active_user_by_id(inactive.pk) is None


def test_list_users_returns_users_in_id_order(user_factory):
    later_user = user_factory()
    earlier_user = user_factory()

    assert list(user_selector.list_users()) == [later_user, earlier_user]


def test_user_exists(user):
    assert user_selector.user_exists(user.pk)
    assert not user_selector.user_exists(999_999)
