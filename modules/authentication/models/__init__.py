"""Models owned by the authentication module (imported for Django discovery)."""

from modules.authentication.models.password_reset import PasswordReset
from modules.authentication.models.student_profile import StudentProfile
from modules.authentication.models.user import User

__all__ = ["PasswordReset", "StudentProfile", "User"]
