from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class AccountManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields["role"] = self.model.Role.ADMIN
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        COORDINATOR = "COORDINATOR", "Coordinator"
        STUDENT = "STUDENT", "Student"

    email = models.EmailField(unique=True)
    # Multiple password-only accounts must coexist under the unique constraint.
    google_sub = models.CharField(  # noqa: DJ001
        max_length=255, unique=True, null=True, editable=False
    )
    role = models.CharField(max_length=11, choices=Role.choices, default=Role.STUDENT)
    objects = AccountManager()

    class Meta(AbstractUser.Meta):
        db_table = "authentication_user"

    @property
    def created_at(self):
        return self.date_joined

    def is_admin(self):
        return self.role == self.Role.ADMIN

    def is_coordinator(self):
        return self.role == self.Role.COORDINATOR

    def is_student(self):
        return self.role == self.Role.STUDENT

    def deactivate(self):
        self.is_active = False
        self.save(update_fields=["is_active"])

    def has_dependent_records(self):
        """Check reverse foreign keys, including hidden membership join tables."""
        for relation in self._meta.get_fields(include_hidden=True):
            if not relation.auto_created or relation.concrete or relation.many_to_many:
                continue
            model = relation.related_model
            # Profile and recovery state belong to the account and cascade with it.
            if model._meta.label_lower in {
                "authentication.studentprofile",
                "authentication.passwordreset",
            }:
                continue
            if model._base_manager.filter(**{relation.field.name: self}).exists():
                return True
        return False

    def __str__(self) -> str:
        return self.get_username()
