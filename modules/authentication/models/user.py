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

    def __str__(self) -> str:
        return self.get_username()
