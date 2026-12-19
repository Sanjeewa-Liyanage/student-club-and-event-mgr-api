from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class StudentProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, related_name="profile", on_delete=models.CASCADE
    )
    registration_number = models.CharField(max_length=50, unique=True)
    full_name = models.CharField(max_length=255)
    faculty = models.CharField(max_length=150)
    degree_programme = models.CharField(max_length=150)
    academic_year = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    phone_number = models.CharField(max_length=30)

    def __str__(self):
        return self.registration_number
