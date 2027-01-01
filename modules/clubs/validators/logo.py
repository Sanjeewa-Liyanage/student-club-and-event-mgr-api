from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

MAX_LOGO_SIZE_BYTES = 2 * 1024 * 1024
ALLOWED_LOGO_FORMATS = {"JPEG", "PNG", "WEBP"}


def validate_club_logo(file) -> None:
    if file.size > MAX_LOGO_SIZE_BYTES:
        raise ValidationError("Logo file size must be 2 MB or less.")
    try:
        image = Image.open(file)
        image_format = image.format
        image.verify()
    except (UnidentifiedImageError, OSError) as exc:
        raise ValidationError("Upload a valid image file.") from exc
    finally:
        file.seek(0)
    if image_format not in ALLOWED_LOGO_FORMATS:
        raise ValidationError("Only JPEG, PNG, and WebP images are allowed.")
