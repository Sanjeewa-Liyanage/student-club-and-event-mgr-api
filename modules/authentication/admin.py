from django.contrib import admin
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from modules.authentication.models import StudentProfile, User


class AdminLoginForm(AdminAuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        field = self.fields["username"]
        field.label = "Username or email"
        field.max_length = 254
        field.widget.attrs["maxlength"] = 254


admin.site.login_form = AdminLoginForm


class OtherAccountDeletionMixin:
    def has_delete_permission(self, request, obj=None):
        owner_id = getattr(obj, "user_id", getattr(obj, "pk", None))
        return (
            request.user.is_admin()
            and owner_id != request.user.pk
            and super().has_delete_permission(request, obj)
        )

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        return actions


@admin.register(StudentProfile)
class StudentProfileAdmin(OtherAccountDeletionMixin, admin.ModelAdmin):
    pass



@admin.register(User)
class UserAdmin(OtherAccountDeletionMixin, DjangoUserAdmin):
    """Admin for the custom user model, reusing Django's secure defaults."""

    fieldsets = (*DjangoUserAdmin.fieldsets, ("Application access", {"fields": ("role",)}))
    add_fieldsets = (*DjangoUserAdmin.add_fieldsets, ("Account", {"fields": ("email", "role")}))

    def get_readonly_fields(self, request, obj=None):
        return () if request.user.is_superuser else ("role",)
