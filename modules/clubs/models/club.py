from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Lower

from modules.clubs.models.category import ClubCategory


class ClubStatus(models.TextChoices):
    ACTIVE = "ACTIVE", "Active"
    INACTIVE = "INACTIVE", "Inactive"


class Club(models.Model):
    name = models.CharField(max_length=150, unique=True)
    description = models.TextField(blank=True)
    category = models.ForeignKey(
        ClubCategory,
        on_delete=models.PROTECT,
        related_name="clubs",
    )
    coordinator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    established_date = models.DateField(null=True, blank=True)
    logo = models.ImageField(upload_to="clubs/logos/", blank=True)
    status = models.CharField(
        max_length=10,
        choices=ClubStatus.choices,
        default=ClubStatus.ACTIVE,
    )

    class Meta:
        ordering = ("name",)
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                name="unique_club_name_ci",
            ),
        ]

    def clean(self) -> None:
        if self.name and Club.objects.exclude(pk=self.pk).filter(name__iexact=self.name).exists():
            raise ValidationError({"name": "A club with this name already exists."})

    def is_managed_by(self, user) -> bool:
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if user.is_admin():
            return True
        return user.is_coordinator() and self.coordinator_id == user.pk

    def assign_coordinator(self, user) -> None:
        if user is not None and not user.is_coordinator():
            raise ValidationError(
                {"coordinator": "Assigned user must have the COORDINATOR role."}
            )
        self.coordinator = user
        self.save(update_fields=["coordinator"])

    def deactivate(self) -> None:
        self.status = ClubStatus.INACTIVE
        self.save(update_fields=["status"])

    def __str__(self) -> str:
        return self.name
