from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Lower


class ClubCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ("name",)
        verbose_name_plural = "club categories"
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                name="unique_club_category_name_ci",
            ),
        ]

    def clean(self) -> None:
        if (
            self.name
            and ClubCategory.objects.exclude(pk=self.pk).filter(name__iexact=self.name).exists()
        ):
            raise ValidationError({"name": "A category with this name already exists."})

    def is_in_use(self) -> bool:
        return self.clubs.exists()

    def __str__(self) -> str:
        return self.name
