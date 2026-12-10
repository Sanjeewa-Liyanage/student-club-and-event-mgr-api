# Module Development Guide

A practical, step-by-step guide to adding a business module. The examples use
a hypothetical `club` module; replace it with the capability you are building
and **only build what the requirements specify**.

Read [architecture.md](architecture.md) first for the rules behind each step.

---

## Checklist

- [ ] 1. Create the package and `AppConfig`
- [ ] 2. Register the app in `config/settings/base.py`
- [ ] 3. Define models and re-export them from `models/__init__.py`
- [ ] 4. Create migrations
- [ ] 5. Write selectors (reads)
- [ ] 6. Write services (writes, business rules)
- [ ] 7. Define module exceptions
- [ ] 8. Write request/response serializers
- [ ] 9. Write views and permissions
- [ ] 10. Configure `urls.py` and mount it in `config/urls.py`
- [ ] 11. Define the public contract (`api/`)
- [ ] 12. Add the `protected` contract to `.importlinter`
- [ ] 13. Write tests
- [ ] 14. Run the quality gate

---

## 1. Create the package

```powershell
New-Item -ItemType Directory -Force modules/club/views, modules/club/services, modules/club/selectors, modules/club/models, modules/club/serializers, modules/club/api, modules/club/permissions, modules/club/validators, modules/club/exceptions, modules/club/migrations, modules/club/tests
```

```bash
mkdir -p modules/club/{views,services,selectors,models,serializers,api,permissions,validators,exceptions,migrations,tests}
```

Add an `__init__.py` to the module root and to every sub-package. Document the
module's purpose and any dependencies on other modules in `modules/club/__init__.py`.

`modules/club/apps.py`:

```python
from django.apps import AppConfig


class ClubConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "modules.club"
    label = "club"
    verbose_name = "Clubs"
```

## 2. Register the app

`config/settings/base.py`:

```python
BUSINESS_MODULES = [
    "modules.authentication",
    "modules.club",
]
```

## 3. Models

`modules/club/models/club.py`:

```python
from django.conf import settings
from django.db import models


class Club(models.Model):
    name = models.CharField(max_length=150, unique=True)
    # Cross-module FK: lazy reference to the user model owned by `authentication`.
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name
```

`modules/club/models/__init__.py` — **required** for Django model discovery:

```python
from modules.club.models.club import Club

__all__ = ["Club"]
```

Use `related_name="+"` on cross-module foreign keys so the other module's model
does not gain a reverse accessor into your module.

## 4. Migrations

```powershell
python manage.py makemigrations club
python manage.py migrate
```

Commit the generated migration files.

## 5. Selectors (reads)

`modules/club/selectors/club_selector.py`:

```python
from django.db.models import QuerySet

from modules.club.models import Club


def list_clubs() -> QuerySet[Club]:
    return Club.objects.select_related("created_by").order_by("name")


def get_club(club_id: int) -> Club | None:
    return Club.objects.filter(pk=club_id).first()
```

Selectors may return QuerySets **inside** the module (views paginate them);
contracts must not.

## 6. Services (writes)

`modules/club/services/club_service.py`:

```python
from django.db import transaction

from modules.authentication.api.contracts import user_exists  # public contract only
from modules.club.exceptions import ClubNameTakenError
from modules.club.models import Club


@transaction.atomic
def create_club(*, name: str, created_by_id: int) -> Club:
    if not user_exists(created_by_id):
        raise ValueError("Unknown user")
    if Club.objects.filter(name__iexact=name).exists():
        raise ClubNameTakenError()
    return Club.objects.create(name=name, created_by_id=created_by_id)
```

Rules: keyword-only arguments, no `request` objects, raise exceptions rather
than returning error codes, wrap multi-write operations in `transaction.atomic()`.

## 7. Exceptions

`modules/club/exceptions/__init__.py`:

```python
from shared.exceptions import ConflictError


class ClubNameTakenError(ConflictError):
    default_message = "A club with this name already exists."
```

The central exception handler turns this into a `409` with
`{"success": false, "error": {"code": "conflict", ...}}`.

## 8. Serializers

`modules/club/serializers/request.py`:

```python
from rest_framework import serializers


class ClubCreateRequestSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
```

`modules/club/serializers/response.py`:

```python
from rest_framework import serializers

from modules.club.models import Club


class ClubResponseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Club
        fields = ("id", "name", "created_at")
        read_only_fields = fields
```

## 9. Views and permissions

`modules/club/permissions/__init__.py` (only when a real rule exists):

```python
from rest_framework.permissions import BasePermission


class IsClubCreator(BasePermission):
    def has_object_permission(self, request, view, obj) -> bool:
        return obj.created_by_id == request.user.pk
```

`modules/club/views/club_views.py`:

```python
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import GenericAPIView

from modules.club.selectors.club_selector import list_clubs
from modules.club.serializers.request import ClubCreateRequestSerializer
from modules.club.serializers.response import ClubResponseSerializer
from modules.club.services.club_service import create_club
from shared.responses import success_response
from shared.responses.schema import error_response, success_envelope


class ClubListCreateView(GenericAPIView):
    # IsAuthenticated is the global default; no need to repeat it.

    def get(self, request):
        page = self.paginate_queryset(list_clubs())
        return self.get_paginated_response(ClubResponseSerializer(page, many=True).data)

    @extend_schema(
        tags=["Clubs"],
        summary="Create a club",
        request=ClubCreateRequestSerializer,
        responses={
            201: success_envelope(ClubResponseSerializer, name="ClubEnvelope"),
            400: error_response("Invalid input."),
            409: error_response("Club name already taken."),
        },
    )
    def post(self, request):
        serializer = ClubCreateRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        club = create_club(**serializer.validated_data, created_by_id=request.user.pk)
        return success_response(ClubResponseSerializer(club).data, status=status.HTTP_201_CREATED)
```

## 10. URLs

`modules/club/urls.py`:

```python
from django.urls import path

from modules.club.views.club_views import ClubListCreateView

app_name = "club"

urlpatterns = [
    path("", ClubListCreateView.as_view(), name="club-list"),
]
```

`config/urls.py`:

```python
api_v1_patterns = [
    path("health/", HealthCheckView.as_view(), name="health"),
    path("auth/", include("modules.authentication.urls")),
    path("clubs/", include("modules.club.urls")),
]
```

Reverse names are namespaced: `reverse("v1:club:club-list")` → `/api/v1/clubs/`.

## 11. Public contract

Only add contracts that another module actually needs.

`modules/club/api/dto.py`:

```python
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ClubDTO:
    id: int
    name: str
```

`modules/club/api/contracts.py`:

```python
from modules.club.api.dto import ClubDTO
from modules.club.selectors import club_selector


def get_club(club_id: int) -> ClubDTO | None:
    club = club_selector.get_club(club_id)
    return ClubDTO(id=club.pk, name=club.name) if club else None


__all__ = ["get_club"]
```

`modules/club/api/events.py` — only if the module publishes business events
(e.g. a frozen `ClubCreated` dataclass). Do not add a message broker to
deliver them; in-process dispatch is sufficient until proven otherwise.

## 12. Architectural boundary

Append to `.importlinter` (the architecture tests fail until you do):

```ini
[importlinter:contract:club-private]
name = club internals are private (other modules must use modules.club.api)
type = protected
protected_modules =
    modules.club.models
    modules.club.services
    modules.club.selectors
    modules.club.serializers
    modules.club.views
    modules.club.permissions
    modules.club.validators
    modules.club.exceptions
    modules.club.admin
    modules.club.migrations
allowed_importers =
    modules.club
```

## 13. Tests

Place tests in `modules/club/tests/`; root `conftest.py` provides `api_client`,
`user_factory`, `user` and `authenticated_client`.

| File | Covers |
|---|---|
| `test_models.py` | Constraints, `__str__`, model validation |
| `test_selectors.py` | Query results, filtering, query count (`django_assert_num_queries`) |
| `test_services.py` | Business rules, error cases, transactional behaviour |
| `test_views.py` | Status codes, envelopes, authentication and permission enforcement |
| `test_contracts.py` | Contract returns DTOs (not ORM instances), `None`/error behaviour, `__all__` |

Cross-module workflows go in `tests/integration/`; full client journeys in
`tests/e2e/`.

## 14. Quality gate

```powershell
ruff format .
ruff check .
lint-imports
pytest
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py spectacular --validate --fail-on-warn --file openapi.yml
```

All must pass before merging.

---

## Do / Don't

| Do | Don't |
|---|---|
| `from modules.authentication.api.contracts import get_user` | `from modules.authentication.models import User` |
| Return DTOs from contracts | Return model instances or QuerySets from contracts |
| Put business rules in services | Put business rules in views or serializers |
| Put queries in selectors | Query the ORM directly in views |
| Raise `shared.exceptions` subclasses | Build error `Response` objects in services |
| Use `settings.AUTH_USER_MODEL` for user FKs | Import the `User` class in another module |
| Keep `shared/` business-agnostic | Add "common" business logic to `shared/` |
