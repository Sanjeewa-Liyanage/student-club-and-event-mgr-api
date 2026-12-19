from django.contrib.auth.backends import ModelBackend

from modules.authentication.models import User


class UsernameOrEmailBackend(ModelBackend):
    """Preserve username precedence for a shared login field."""

    def authenticate(self, request, username=None, password=None, email=None, **kwargs):
        if password is None or not (username or email):
            return None
        try:
            if email:
                user = User.objects.get(email__iexact=email)
            else:
                try:
                    user = User.objects.get_by_natural_key(username)
                except User.DoesNotExist:
                    if "@" not in username:
                        raise
                    user = User.objects.get(email__iexact=username)
        except (User.DoesNotExist, User.MultipleObjectsReturned):
            # Match Django's password hashing cost on failed lookups.
            User().set_password(password)
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
