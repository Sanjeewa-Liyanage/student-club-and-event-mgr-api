import os

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from modules.authentication.models import User
from modules.authentication.services.user_service import create_account


class Command(BaseCommand):
    help = "Create eight example accounts. Set SEED_USERS_PASSWORD for local sign-in."

    @transaction.atomic
    def handle(self, *args, **options):
        password = os.environ.get("SEED_USERS_PASSWORD") or None
        created = 0
        for role, count in [
            (User.Role.ADMIN, 1),
            (User.Role.COORDINATOR, 2),
            (User.Role.STUDENT, 5),
        ]:
            for index in range(1, count + 1):
                username = f"demo_{role.lower()}{index}"
                email = f"{username}@example.invalid"
                existing = User.objects.filter(username=username).first()
                if existing:
                    if existing.email != email or existing.role != role:
                        raise CommandError(f"Existing account conflicts with {username}.")
                    continue
                if User.objects.filter(email__iexact=email).exists():
                    raise CommandError(f"Email already in use for {username}.")
                profile = None
                if role == User.Role.STUDENT:
                    profile = dict(
                        registration_number=f"DEMO-{index:03d}",
                        full_name=f"Demo Student {index}",
                        faculty="Computing",
                        degree_programme="Software Engineering",
                        academic_year=(index - 1) % 4 + 1,
                        phone_number=f"000000000{index}",
                    )
                if password:
                    try:
                        validate_password(password, User(username=username, email=email))
                    except ValidationError as exc:
                        raise CommandError(" ".join(exc.messages)) from exc
                create_account(
                    username=username, email=email, role=role, profile=profile, password=password
                )
                created += 1
        self.stdout.write(f"Created {created} demo accounts. Existing accounts unchanged.")
        if created and not password:
            self.stdout.write("New accounts have unusable passwords. Set them with changepassword.")
