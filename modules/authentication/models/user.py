"""Custom user model."""

from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Application user.

    Extends Django's `AbstractUser` without changes for now. Defining a custom
    model before the first migration means identity fields can be added later
    without a disruptive user-model swap.
    """

    class Meta(AbstractUser.Meta):
        db_table = "authentication_user"

    def __str__(self) -> str:
        return self.get_username()
