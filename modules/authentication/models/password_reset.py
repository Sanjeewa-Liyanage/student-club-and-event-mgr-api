from django.conf import settings
from django.db import models


class PasswordReset(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    digest = models.CharField(max_length=64)
    issued_at = models.DateTimeField()
    verified_at = models.DateTimeField(null=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    window_start = models.DateTimeField()
    sent = models.PositiveSmallIntegerField(default=0)

    def __str__(self):
        return f"Password recovery for user {self.user_id}"
