from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from modules.authentication.models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    """Admin for the custom user model, reusing Django's secure defaults."""
