import logging
import secrets
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import BoundedSemaphore

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac

from modules.authentication.models import PasswordReset, User
from modules.authentication.services.user_service import change_password
from shared.exceptions import ValidationFailedError

logger = logging.getLogger(__name__)
_workers = ThreadPoolExecutor(max_workers=4)
_slots = BoundedSemaphore(32)
LIFETIME = timedelta(minutes=10)


def _digest(user, issued_at, otp):
    # Changing either account credential invalidates an outstanding code.
    value = f"{user.pk}:{issued_at.isoformat()}:{user.email}:{user.password}:{otp}"
    return salted_hmac("clubsync.password-reset", value, algorithm="sha256").hexdigest()


def _deliver(email, otp):
    try:
        send_mail(
            "ClubSync password reset code",
            f"Your ClubSync password reset code is {otp}. It expires in 10 minutes. "
            "Never share this code. If you did not request it, ignore this email.",
            settings.DEFAULT_FROM_EMAIL,
            [email],
        )
    except Exception:
        # SMTP exceptions can include recipient addresses and message contents.
        logger.error("Password reset delivery failed. Check Gmail SMTP settings.")
    finally:
        _slots.release()


def _queue_email(email, otp):
    # Keep SMTP latency out of the response for both known and unknown emails.
    if _slots.acquire(blocking=False):
        _workers.submit(_deliver, email, otp)
    else:
        logger.warning("Password reset mail queue full.")


def _account(email):
    users = User.objects.select_for_update().filter(email__iexact=email)
    try:
        user = users.get()
    except (User.DoesNotExist, User.MultipleObjectsReturned):
        return None
    return user if user.is_active and user.has_usable_password() else None


@transaction.atomic
def request_reset(*, email):
    user = _account(email)
    if not user:
        return
    now = timezone.now()
    reset = PasswordReset.objects.filter(user=user).first()
    if reset is None:
        reset = PasswordReset(user=user, window_start=now)
    elif now - reset.issued_at < timedelta(minutes=1):
        return
    if now - reset.window_start >= timedelta(hours=1):
        reset.window_start = now
        reset.sent = 0
    if reset.sent >= 5:
        return
    otp = f"{secrets.randbelow(1_000_000):06d}"
    reset.digest = _digest(user, now, otp)
    reset.issued_at = now
    reset.verified_at = None
    reset.attempts = 0
    reset.sent += 1
    reset.save()
    transaction.on_commit(lambda: _queue_email(user.email, otp))


@transaction.atomic
def verify_otp(*, email, otp):
    user = _account(email)
    if not user:
        return None
    reset = PasswordReset.objects.select_for_update().filter(user=user).first()
    if (
        not reset
        or reset.verified_at
        or reset.attempts >= 5
        or timezone.now() - reset.issued_at >= LIFETIME
    ):
        return None
    if not constant_time_compare(reset.digest, _digest(user, reset.issued_at, otp)):
        # Return normally so the failed attempt commits.
        reset.attempts += 1
        reset.save(update_fields=["attempts"])
        return None
    token = secrets.token_urlsafe(32)
    reset.verified_at = timezone.now()
    reset.digest = _digest(user, reset.verified_at, token)
    reset.save(update_fields=["verified_at", "digest"])
    return token


@transaction.atomic
def reset_password(*, email, reset_token, new_password):
    user = _account(email)
    if not user:
        return False
    reset = PasswordReset.objects.select_for_update().filter(user=user).first()
    if (
        not reset
        or not reset.verified_at
        or timezone.now() - reset.verified_at >= timedelta(minutes=5)
        or not constant_time_compare(reset.digest, _digest(user, reset.verified_at, reset_token))
    ):
        return False
    if user.check_password(new_password):
        raise ValidationFailedError(details={"new_password": ["Choose a different password."]})
    try:
        validate_password(new_password, user=user)
    except ValidationError as exc:
        raise ValidationFailedError(details={"new_password": exc.messages}) from exc
    change_password(user=user, new_password=new_password)
    reset.digest = ""
    reset.save(update_fields=["digest"])
    return True
