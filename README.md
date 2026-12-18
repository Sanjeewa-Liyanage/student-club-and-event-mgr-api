# Student Club and Event Manager — Backend API

Django REST API backend built as a **feature-based modular monolith** with
explicit module contracts and a service layer.

> **Status:** initialised backend foundation. Identity and JWT authentication
> are in place; no club or event business functionality has been implemented
> yet because the business requirements have not been provided.

## Contents

1. [Project Overview](#1-project-overview)
2. [Technology Stack](#2-technology-stack)
3. [Software Architecture](#3-software-architecture)
4. [Folder Structure](#4-folder-structure)
5. [Prerequisites](#5-prerequisites)
6. [Installation and Setup](#6-installation-and-setup)
7. [Development Commands](#7-development-commands)
8. [Creating a New Business Module](#8-creating-a-new-business-module)
9. [Inter-Module Communication](#9-inter-module-communication)
10. [API Development Guidelines](#10-api-development-guidelines)
11. [Environment Configuration](#11-environment-configuration)
12. [Testing Guidelines](#12-testing-guidelines)
13. [Security Guidelines](#13-security-guidelines)
14. [Architectural Rules](#14-architectural-rules)
15. [Current Implementation Status](#15-current-implementation-status)

Further reading: [docs/architecture.md](docs/architecture.md) ·
[docs/module-development.md](docs/module-development.md)

---

## 1. Project Overview

This repository is the backend for a student club and event management system.
It runs on its own and serves a JSON REST API under `/api/v1/` for a separate
frontend, which is not part of this repository.

**Current scope:**

- The project skeleton: settings for each environment, module layout, shared
  components, infrastructure and integration packages.
- A custom user model and JWT login, refresh and current-user endpoints.
- A standard JSON response format, central error handling and a health check.
- Tooling: pytest, Ruff, Import Linter, and architecture tests that enforce
  module boundaries.

**Not in scope yet:** clubs, events, memberships, roles, registration and other
business features. They will be added as business modules once their
requirements are defined.

## 2. Technology Stack

| Technology | Version | Purpose |
|---|---|---|
| Python | 3.10+ (verified on 3.10.0) | Language runtime |
| Django | 4.2.30 (LTS) | Web framework, ORM, migrations, admin |
| Django REST Framework | 3.16.1 | REST views, serializers, exception handling, pagination, throttling |
| djangorestframework-simplejwt | 5.5.1 | JWT access and refresh tokens |
| django-cors-headers | 4.9.0 | CORS for the separate frontend, configured from environment variables |
| drf-spectacular | 0.30.0 | OpenAPI 3 schema generation and Swagger UI |
| django-environ | 0.14.0 | Reads `.env` files and typed environment variables |
| mysqlclient | 2.3.2 | MySQL database driver |
| MySQL | 8.0+ recommended | Main database |
| pytest | 9.1.1 | Test runner (9.2.0 crashes internally with pytest-django 4.14, so it is not used) |
| pytest-django | 4.14.0 | Django integration for pytest |
| Ruff | 0.17.6 | Linter and formatter |
| Import Linter | 2.15 | Enforces architectural import contracts |

Pinned versions are recorded in [requirements/](requirements/).

## 3. Software Architecture

### Feature-based modular monolith

The application is **one Django project, deployed as one unit, with one MySQL
database**. Code is organised by **business capability**. Each capability is a
self-contained Django app under `modules/` that owns its models, business
logic, endpoints and tests. There is no global `models/` or `services/`
directory.

```mermaid
flowchart TD
    config --> modules
    config --> infrastructure
    modules --> integration
    modules --> infrastructure
    modules --> shared
    integration --> infrastructure
    integration --> shared
    infrastructure --> shared
```

Dependencies only point downwards. `shared` depends on nothing in the project,
and `infrastructure` and `integration` never depend on business modules.

### Module independence and explicit contracts

- A module's internals (models, services, selectors, serializers, views,
  permissions, validators, exceptions) are **private** to that module.
- Other modules may only use the module's **public API** in
  `modules/<name>/api/`:
  - `contracts.py`: typed functions.
  - `dto.py`: frozen dataclass DTOs.
  - `events.py`: business events, when needed.
- Contracts never return ORM objects or QuerySets.

### Services and selectors

| Layer | Responsibility |
|---|---|
| **Services** (`services/`) | Business rules, writes, `transaction.atomic()`, calls to other modules' contracts. Never handle HTTP objects. |
| **Selectors** (`selectors/`) | Reads and queries through the Django ORM, using `select_related` and `prefetch_related` where needed. |
| **Views** (`views/`) | HTTP only: validate input with a serializer, call a service or selector, return a response. |

### Data ownership

Every module owns its tables. Only its own services and selectors read or write
them. Other modules refer to that data by ID and read it through contracts.
When a foreign key across modules is unavoidable, use a lazy string reference
such as `settings.AUTH_USER_MODEL`.

### Single deployment

There are no microservices, message brokers or distributed caches. Because
modules already communicate only through contracts, any of them could be moved
into a separate service later if that becomes necessary.

Full details are in [docs/architecture.md](docs/architecture.md).

## 4. Folder Structure

The specification's `backend/` root corresponds to this repository's root.

```
.
├── config/                         # Composition root
│   ├── settings/
│   │   ├── __init__.py
│   │   ├── base.py                 # Common settings
│   │   ├── development.py          # Local development
│   │   ├── production.py           # Hardened, strict env validation
│   │   └── test.py                 # Isolated test settings
│   ├── __init__.py
│   ├── env.py                      # .env loader (never overrides real env vars)
│   ├── health.py                   # Health check + JSON 404/500 handlers
│   ├── urls.py                     # /admin/, /api/v1/...
│   ├── asgi.py
│   └── wsgi.py
├── modules/                        # Business modules (Django apps)
│   ├── __init__.py
│   └── authentication/             # Identity + JWT (see structure below)
├── shared/                         # Business-independent building blocks
│   ├── constants/                  # API_VERSION, API_PREFIX
│   ├── enums/                      # ErrorCode
│   ├── exceptions/                 # ApplicationError hierarchy + DRF exception handler
│   ├── responses/                  # Response envelope + StandardPagination
│   ├── utils/                      # (empty) reusable helpers
│   └── validators/                 # (empty) general validators
├── infrastructure/                 # Technical, application-wide concerns
│   ├── security/                   # Production configuration guards
│   ├── database/                   # MySQL config builder, DB health probe
│   ├── middleware/                 # RequestIDMiddleware
│   ├── logging/                    # LOGGING builder, redaction + request-id filters
│   ├── caching/                    # (placeholder) LocMem cache in use
│   └── messaging/                  # (placeholder) no broker required yet
├── integration/                    # External-system adapters (placeholders)
│   ├── email/
│   ├── storage/
│   └── external_apis/
├── tests/                          # Cross-cutting tests
│   ├── architecture/               # Boundary/layer/cycle checks + import-linter run
│   ├── integration/                # Health, error handling, security configuration
│   └── e2e/                        # Login → protected call → refresh; CORS
├── requirements/
│   ├── base.txt
│   ├── development.txt
│   └── production.txt
├── docs/
│   ├── architecture.md
│   └── module-development.md
├── media/                          # User uploads (git-ignored)
├── static/                         # collectstatic output (git-ignored)
├── conftest.py                     # Shared pytest fixtures
├── manage.py
├── pyproject.toml                  # Ruff + pytest configuration
├── .importlinter                   # Architectural import contracts
├── .env.example
├── .gitignore
└── README.md
```

### Root directories and files

| Path | Responsibility |
|---|---|
| `config/` | Settings, root URL configuration, WSGI/ASGI, health endpoint. Connects modules and infrastructure. |
| `config/settings/base.py` | Installed apps, middleware, DRF, Simple JWT, CORS, i18n/timezone, security headers, logging. |
| `config/settings/development.py` | `DEBUG` from env, MySQL with lenient validation, development CORS, browsable API, console email. |
| `config/settings/production.py` | `DEBUG=False`, required env vars, HTTPS redirect, HSTS, secure cookies. |
| `config/settings/test.py` | In-memory SQLite (or MySQL `test_<DB_NAME>`), fast hasher, relaxed throttle. |
| `modules/` | One Django app per business capability. |
| `shared/` | Exceptions, response envelope, pagination, enums, constants. Must not import project packages. |
| `infrastructure/` | Security guards, DB configuration, middleware, logging. Must not import `modules` or `integration`. |
| `integration/` | Adapters for external services. Must not import `modules`. |
| `tests/` | Integration, end-to-end and architecture tests. Unit tests live inside each module. |
| `requirements/` | Pinned dependencies per environment. |
| `docs/` | Architecture and module development guides. |
| `pyproject.toml` | Ruff and pytest configuration. |
| `.importlinter` | Layer, acyclic and protected-module contracts. |
| `.env.example` | Documented environment variable template. |
| `conftest.py` | Fixtures: `api_client`, `user_factory`, `user`, `authenticated_client`. |

### Business module structure

```
modules/authentication/
├── __init__.py
├── apps.py                    # AuthenticationConfig (label "authentication")
├── admin.py                   # User admin
├── urls.py                    # token/, token/refresh/, me/, register/, users/
├── views/auth_views.py        # TokenObtainView, TokenRefreshView, CurrentUserView
├── views/user_views.py        # Registration and admin-only user management
├── services/token_service.py  # obtain_token_pair, refresh_token_pair
├── services/user_service.py   # register_user, update_user, deactivate_user
├── selectors/user_selector.py # User reads and list_users
├── models/
│   ├── __init__.py            # re-exports User (Django model discovery)
│   └── user.py                # User(AbstractUser)
├── serializers/
│   ├── request.py             # TokenObtain/TokenRefresh request serializers
│   └── response.py            # TokenPair / CurrentUser response serializers
├── api/
│   ├── contracts.py           # get_user, user_exists  (PUBLIC)
│   └── dto.py                 # UserDTO                (PUBLIC)
├── permissions/               # none needed yet
├── validators/                # none needed yet
├── exceptions/                # InvalidCredentialsError, InvalidTokenError
├── migrations/0001_initial.py
└── tests/                     # test_models/selectors/services/views/contracts
```

| Package | Responsibility |
|---|---|
| `views/` | HTTP handling, authentication and permission checks, calls to serializers and services or selectors. No business logic. |
| `services/` | Business operations, writes, transactions, rule enforcement, calls to other modules' contracts. |
| `selectors/` | Reads and query optimisation. |
| `models/` | ORM models, relationships, constraints. Re-exported from `models/__init__.py`. |
| `serializers/` | `request.py` validates input; `response.py` shapes output. |
| `api/` | Public interface: `contracts.py`, `dto.py`, and `events.py` when needed. |
| `permissions/` | Module-specific authorisation rules. |
| `validators/` | Reusable module-specific validation. |
| `exceptions/` | Module exceptions, which subclass `shared.exceptions`. |
| `tests/` | Module unit and API tests. |

`api/events.py` is not created because the module publishes no events. Add
files only when they are needed.

## 5. Prerequisites

| Requirement | Notes |
|---|---|
| Python 3.10 or newer | Django 4.2 requires 3.10+. Verified on 3.10.0. |
| MariaDB 10.4+ or MySQL 8.0+ | A server you can reach, and an account that can create a database. |
| MySQL client libraries | The `mysqlclient` package ships Windows wheels. On Linux install `pkg-config`, `default-libmysqlclient-dev` (Debian/Ubuntu) or `mysql-devel` (RHEL), plus a C compiler. On macOS run `brew install mysql-client pkg-config`. |
| Git | Version control. |
| Environment | A `.env` file created from `.env.example`. See [§11](#11-environment-configuration). |

No Node.js or frontend tooling is needed.

## 6. Installation and Setup

### 6.1 Create and activate a virtual environment

Windows (PowerShell):

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 6.2 Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements/development.txt
```

For production, install `requirements/production.txt` instead.

### 6.3 Create the MySQL database

Connect as an administrative MySQL user (`mysql -u root -p`) and run the
following, replacing the password:

```sql
CREATE DATABASE student_club_event_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'club_app'@'localhost' IDENTIFIED BY 'choose-a-strong-password';
GRANT ALL PRIVILEGES ON student_club_event_db.* TO 'club_app'@'localhost';
-- Only needed for running tests against MySQL (TEST_USE_MYSQL=True):
GRANT ALL PRIVILEGES ON test_student_club_event_db.* TO 'club_app'@'localhost';
FLUSH PRIVILEGES;
```

### 6.4 Configure environment variables

Windows:

```powershell
Copy-Item .env.example .env
```

Linux/macOS:

```bash
cp .env.example .env
```

Then edit `.env` and set at least `DB_NAME`, `DB_USER` and `DB_PASSWORD`. Also
set `SECRET_KEY`. You can generate one with:

```powershell
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

### 6.5 Apply migrations

```powershell
python manage.py migrate
```

### 6.6 Create a superuser

```powershell
python manage.py createsuperuser
```

### 6.7 Start the development server

```powershell
python manage.py runserver
```

Then check that it works:

- Health check: <http://127.0.0.1:8000/api/v1/health/>
- Swagger UI: <http://127.0.0.1:8000/api/v1/docs/>
- Admin: <http://127.0.0.1:8000/admin/>

`runserver` checks for unapplied migrations at startup, so it needs a working
database connection.

## 7. Development Commands

Run all commands from the repository root with the virtual environment active.

| Task | Command |
|---|---|
| Start the application | `python manage.py runserver` |
| Create migrations | `python manage.py makemigrations` (or `makemigrations <app_label>`) |
| Check for missing migrations | `python manage.py makemigrations --check --dry-run` |
| Apply migrations | `python manage.py migrate` |
| Run all tests | `pytest` |
| Run one module's tests | `pytest modules/authentication` |
| Run architecture tests | `pytest -m architecture` |
| Run architecture validation | `lint-imports` |
| Run the linter | `ruff check .` |
| Auto-fix lint issues | `ruff check . --fix` |
| Format source code | `ruff format .` |
| Check formatting | `ruff format --check .` |
| Check Django configuration | `python manage.py check` |
| Production deployment checks | `python manage.py check --deploy --settings=config.settings.production` (needs production env vars) |
| Create superuser | `python manage.py createsuperuser` |
| Collect static files | `python manage.py collectstatic` |

## 8. Creating a New Business Module

Summary only. The full guide with code is in
[docs/module-development.md](docs/module-development.md).

1. **Create the module.** Make the package `modules/<name>/` with the standard
   sub-packages, each with an `__init__.py`.
2. **Register its AppConfig.** Write `apps.py` with `name = "modules.<name>"`
   and `label = "<name>"`, and add the module to `BUSINESS_MODULES` in
   `config/settings/base.py`.
3. **Define models.** Put them in `models/<model>.py` and re-export them from
   `models/__init__.py`. Reference other modules' models with lazy strings
   (`settings.AUTH_USER_MODEL`, `related_name="+"`).
4. **Create selectors and services.** Reads go in `selectors/`. Writes and
   business rules go in `services/`, using `transaction.atomic()` where needed.
5. **Implement serializers and views.** Request serializers validate input,
   response serializers shape output, and views stay thin.
6. **Configure URLs.** Set `app_name = "<name>"` in the module's `urls.py` and
   include it in `api_v1_patterns` in `config/urls.py`.
7. **Define public contracts.** Add typed functions in `api/contracts.py`
   that return DTOs from `api/dto.py`. Only expose what another module needs.
8. **Implement permissions.** Put `BasePermission` subclasses in
   `permissions/` when a real authorisation rule exists.
9. **Create migrations.** Run `python manage.py makemigrations <name>`.
10. **Write tests.** Use `tests/test_models.py`, `test_services.py`,
    `test_selectors.py`, `test_views.py` and `test_contracts.py`.
11. **Configure architectural boundaries.** Add a `protected` contract for the
    module to `.importlinter`. The architecture tests fail until you do.
12. **Document the endpoints.** Add `@extend_schema` to each view method
    (see [§10](#testing-the-api-with-swagger-ui)).
13. **Run the quality gate.** Run `ruff format .`, `ruff check .`,
    `lint-imports`, `pytest`, `python manage.py check` and
    `python manage.py spectacular --validate --fail-on-warn`.

## 9. Inter-Module Communication

Modules call each other in-process through the other module's public contract.
They never call each other over internal HTTP.

**Permitted:**

```python
# modules/club/services/club_service.py
from modules.authentication.api.contracts import get_user
from modules.authentication.api.dto import UserDTO


def assign_owner(*, club_id: int, user_id: int) -> None:
    owner: UserDTO | None = get_user(user_id)  # immutable DTO, no ORM leakage
    ...
```

**Prohibited:**

```python
from modules.authentication.models import User  # internal model
from modules.authentication.selectors.user_selector import get_user_by_id  # internal selector
from modules.authentication.services.token_service import obtain_token_pair  # internal service
from modules.authentication.serializers.response import CurrentUserResponseSerializer
```

**Why contracts and DTOs:**

- **Stable surface.** The owning module can refactor its models, queries and
  services freely as long as its contract signatures stay the same.
- **No ORM leakage.** Callers cannot write to another module's tables or
  trigger lazy queries on another module's models.
- **Clear dependency graph.** Every cross-module dependency is a visible import
  of `modules.<x>.api`. Import Linter and the architecture tests check that
  the graph has no cycles.

```mermaid
sequenceDiagram
    participant A as Module A service
    participant C as Module B api.contracts
    participant S as Module B selector/service
    A->>C: get_user(42)
    C->>S: get_user_by_id(42)
    S-->>C: User (ORM, private)
    C-->>A: UserDTO (frozen dataclass)
```

## 10. API Development Guidelines

### Versioning

All endpoints are under `/api/v1/`, defined by `shared.constants.API_PREFIX`.
A breaking change requires a new version prefix (`/api/v2/`) next to the
existing one. Additive, non-breaking changes stay in the current version.

### Endpoints available now

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/v1/health/` | Public | Liveness and database check. Returns `200` or `503`. |
| POST | `/api/v1/auth/register/` | Public, throttled | Create a student account with a nested profile |
| POST | `/api/v1/auth/token/` | Public, throttled | `{username, password}` or `{email, password}` → `{access, refresh}` |
| POST | `/api/v1/auth/token/refresh/` | Public | `{refresh}` → `{access, refresh}` |
| GET | `/api/v1/auth/me/` | Bearer token | Current account, role and nested profile |
| POST | `/api/v1/auth/change-password/` | Bearer token | Change password and invalidate previous tokens |
| GET | `/api/v1/auth/users/` | ADMIN bearer token | Paginated search with role and active filters |
| POST | `/api/v1/auth/users/` | ADMIN bearer token | Create a student, coordinator or administrator |
| GET, PATCH, DELETE | `/api/v1/auth/users/{id}/` | ADMIN bearer token | Read/update a user; DELETE deactivates the account |
| GET | `/api/v1/schema/` | Public, when docs are enabled | OpenAPI 3 schema (YAML, or JSON with `?format=json`) |
| GET | `/api/v1/docs/` | Public, when docs are enabled | Swagger UI |
| — | `/admin/` | Django session | Django admin |

### Testing the API with Swagger UI

Swagger UI is available at `/api/v1/docs/` whenever `API_DOCS_ENABLED` is
true. That is the default in development; production turns it off.

1. Start the server with `python manage.py runserver` and open
   <http://127.0.0.1:8000/api/v1/docs/>.
2. Expand **POST /api/v1/auth/token/**, click **Try it out**, enter a
   username and password (for example, your superuser), then click **Execute**.
3. Copy the `data.access` value from the response.
4. Click **Authorize** at the top of the page, paste the token **without** the
   `Bearer ` prefix, and click **Authorize**. The token is kept across page
   reloads.
5. Protected endpoints such as **GET /api/v1/auth/me/** (shown with a lock
   icon) now send `Authorization: Bearer <token>`.

Access tokens expire after `JWT_ACCESS_TOKEN_LIFETIME_MINUTES` (15 by
default). To get a new one, call **POST /api/v1/auth/token/refresh/** and
authorise again.

To export the schema for Postman, Insomnia or client code generation:

```powershell
python manage.py spectacular --validate --file openapi.yml
```

#### Documenting new endpoints

`APIView` subclasses do not declare their serializers, so annotate each method
with `@extend_schema`. Use the envelope helpers in `shared.responses.schema` so
the documented shape matches the real response:

```python
from drf_spectacular.utils import extend_schema

from shared.responses.schema import error_response, success_envelope


@extend_schema(
    tags=["Clubs"],
    summary="Create a club",
    request=ClubCreateRequestSerializer,
    responses={
        201: success_envelope(ClubResponseSerializer, name="ClubEnvelope"),
        400: error_response("Invalid input."),
    },
)
def post(self, request): ...
```

`python manage.py spectacular --validate --fail-on-warn` fails if any endpoint
is left undocumented or ambiguous. Run it before merging.

### Conventions

- Resource paths use plural nouns, lowercase with hyphens, and a trailing
  slash, e.g. `/api/v1/clubs/`.
- HTTP methods: `GET` reads, `POST` creates or runs an action, `PUT`/`PATCH`
  updates, `DELETE` removes.
- Status codes: `200`, `201` on create, `204` on delete, `400` for validation
  errors, `401` when unauthenticated, `403` when forbidden, `404`, `405`,
  `409` for conflicts, `429` when throttled, `500`, and `503` for an unhealthy
  health check.
- URL names are namespaced: `reverse("v1:<module>:<name>")`.

### Authentication

`JWTAuthentication` and `IsAuthenticated` are the global defaults. Clients send
`Authorization: Bearer <access_token>`. A public endpoint must opt out
explicitly with `permission_classes = [AllowAny]`.

### Validation

All input goes through a request serializer, called with
`serializer.is_valid(raise_exception=True)`. Business-rule failures in services
raise `shared.exceptions.ValidationFailedError` or another `ApplicationError`
subclass.

### Response structure

```json
{ "success": true, "data": { "access": "…", "refresh": "…" } }
```

Paginated lists (`?page=2&page_size=50`, maximum 100, default 20):

```json
{ "success": true, "data": [ … ],
  "meta": { "pagination": { "count": 120, "page": 2, "page_size": 50,
                            "total_pages": 3, "next": "…", "previous": "…" } } }
```

### Error handling

```json
{ "success": false,
  "error": { "code": "validation_error", "message": "Invalid input.",
             "details": { "username": ["This field is required."] } } }
```

`error.code` is one of `shared.enums.ErrorCode`: `validation_error`,
`authentication_failed`, `not_authenticated`, `permission_denied`, `not_found`,
`method_not_allowed`, `conflict`, `throttled`, `bad_request`,
`unsupported_media_type` or `server_error`.

Unexpected exceptions are logged on the server and returned as a generic `500`.
Stack traces, SQL and exception messages are never sent to clients. Every
response carries an `X-Request-ID` header that matches the server logs.

## 11. Environment Configuration

| Variable | Purpose | Required | Environments |
|---|---|---|---|
| `DJANGO_SETTINGS_MODULE` | Selects the settings module | No (`manage.py` defaults to development; `wsgi`/`asgi` default to production) | All |
| `SECRET_KEY` | Signing key for sessions, CSRF and JWTs | **Yes in production** (≥50 chars, not a placeholder). Development falls back to an insecure key. | All |
| `DEBUG` | Debug mode | No (default `True` in development; always `False` in production) | Development |
| `ALLOWED_HOSTS` | Host names the API serves, comma-separated | **Yes in production** (no `*`) | All |
| `DB_NAME` | MySQL database name | **Yes** (development and production) | Dev, Prod |
| `DB_USER` | MySQL user | **Yes** | Dev, Prod |
| `DB_PASSWORD` | MySQL password | **Yes** | Dev, Prod |
| `DB_HOST` | MySQL host | No (`localhost`) | Dev, Prod |
| `DB_PORT` | MySQL port | No (`3306`) | Dev, Prod |
| `DB_CONN_MAX_AGE` | Persistent connection lifetime in seconds | No (`60`) | Dev, Prod |
| `CORS_ALLOWED_ORIGINS` | Frontend origins, comma-separated | **Yes in production** (no `*`) | All |
| `TIME_ZONE` | Application timezone | No (`Asia/Colombo`) | All |
| `LOG_LEVEL` | Application log level | No (`DEBUG` in development, `INFO` in production; tests use `WARNING`) | Dev, Prod |
| `JWT_ACCESS_TOKEN_LIFETIME_MINUTES` | Access token lifetime | No (`15`) | All |
| `JWT_REFRESH_TOKEN_LIFETIME_DAYS` | Refresh token lifetime | No (`1`) | All |
| `AUTH_LOGIN_THROTTLE_RATE` | Login rate limit, e.g. `10/minute` | No (`10/minute`) | Dev, Prod |
| `SECURE_SSL_REDIRECT` | Redirect HTTP to HTTPS | No (`True`) | Production |
| `SECURE_PROXY_SSL_HEADER_ENABLED` | Trust `X-Forwarded-Proto` from a TLS-terminating proxy | No (`False`) | Production |
| `SECURE_HSTS_SECONDS` | HSTS max-age | No (`31536000`) | Production |
| `CSRF_TRUSTED_ORIGINS` | Trusted origins for admin form posts | No | Production |
| `API_DOCS_ENABLED` | Serve `/api/v1/schema/` and the Swagger UI at `/api/v1/docs/` | No (`True` in development, `False` in production) | Dev, Prod |
| `TEST_USE_MYSQL` | Run tests on MySQL (`test_<DB_NAME>`) instead of SQLite | No (`False`) | Test |

`.env` is listed in `.gitignore`. Variables already set in the process
environment take precedence over `.env`. Never commit real secrets.

## 12. Testing Guidelines

### Organisation

| Location | Type |
|---|---|
| `modules/<name>/tests/test_models.py` | Model tests |
| `modules/<name>/tests/test_selectors.py` | Query tests |
| `modules/<name>/tests/test_services.py` | Unit tests for business rules |
| `modules/<name>/tests/test_views.py` | API endpoint, authentication, permission and throttling tests |
| `modules/<name>/tests/test_contracts.py` | Public contract tests (DTOs, not ORM objects) |
| `tests/integration/` | Cross-cutting behaviour: health, error envelope, security configuration, log redaction, request IDs |
| `tests/e2e/` | Full client journeys over HTTP |
| `tests/architecture/` | Import boundaries, layer direction, module cycles, module structure, Import Linter |

### Execution

```powershell
pytest                              # everything
pytest modules/authentication       # one module
pytest -m architecture              # architecture only
pytest -m e2e                       # end-to-end only
pytest -k token -vv                 # by keyword
```

### Isolation

`pyproject.toml` passes `--ds=config.settings.test`. This takes precedence
over any `DJANGO_SETTINGS_MODULE` set in the shell, so tests always use the
test settings. By default they run on in-memory SQLite and can never touch
your development or production database. To also test against MySQL:

```powershell
$env:TEST_USE_MYSQL = "True"; pytest
```

Django then creates and drops a separate `test_<DB_NAME>` database.

### Conventions

- Arrange, act, assert, with one behaviour per test.
- Use the root `conftest.py` fixtures: `api_client`, `user_factory`, `user`,
  `authenticated_client`.
- Test behaviour that matters, not implementation details. Do not add tests
  only to raise coverage.

## 13. Security Guidelines

- **Authentication.** Stateless JWTs from Simple JWT, sent as
  `Authorization: Bearer` headers. Access tokens last 15 minutes and refresh
  tokens 1 day by default. Inactive users are rejected at login and at refresh.
  The login endpoint is rate-limited.
- **Passwords.** Hashed with Django's PBKDF2-SHA256 and checked by Django's
  four password validators.
- **Secure by default.** Every endpoint requires authentication unless it
  explicitly allows public access.
- **Authorisation.** Business permissions belong to the module that owns the
  resource (`modules/<name>/permissions/`). No roles are defined yet.
- **Environment protection.** Production refuses to start if `SECRET_KEY`,
  `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS` or the database credentials are
  missing or insecure. `DEBUG` is always `False` in production.
- **HTTPS (production).** SSL redirect, HSTS for one year including
  subdomains, secure and HttpOnly cookies, `nosniff`, `X-Frame-Options: DENY`,
  `same-origin` referrer and opener policies.
- **CORS.** Only origins listed in `CORS_ALLOWED_ORIGINS`, only for `/api/*`,
  with credentials disabled.
- **Logging.** A filter masks passwords, tokens, secrets, `Authorization`
  headers and cookies in log messages. SQL logging is kept at `WARNING`.
  Request IDs connect log lines to responses.
- **API docs.** The schema and Swagger UI list every endpoint. They are
  turned off in production unless `API_DOCS_ENABLED=True` is set. If you
  enable them, consider restricting access at the proxy.
- **Error responses.** No stack traces or internal messages are sent to
  clients.
- **Production checklist.** Run `python manage.py check --deploy` with
  production settings. The only expected warning is `security.W021` (HSTS
  preload), which you should turn on deliberately once the domain is ready.
  Serve the app behind HTTPS, and set `SECURE_PROXY_SSL_HEADER_ENABLED=True`
  if the proxy terminates TLS.

## 14. Architectural Rules

1. Business code lives in `modules/<name>/`. There is no global `models/` or
   `services/` directory.
2. Other modules may only import `modules.<name>.api.*`.
3. Contracts return DTOs or primitives, never ORM instances or QuerySets.
4. Module dependencies must not form cycles.
5. Views contain no business logic or complex queries.
6. Services contain business logic and never use HTTP request or response
   objects.
7. Selectors handle reads. Services handle writes, inside
   `transaction.atomic()` where consistency matters.
8. `shared/` is business-agnostic and imports no project packages.
9. `infrastructure/` and `integration/` never import `modules/`.
10. Use lazy string references for cross-module foreign keys, and document
    them.
11. No internal HTTP calls between modules.
12. No repository layer, Redis, Celery or brokers without a concrete
    requirement.
13. Secrets come only from the environment.
14. Every new module gets a `protected` contract in `.importlinter`.

Rules 2, 4, 8, 9 and 14 are checked automatically by `lint-imports` and
`pytest -m architecture`.

## 15. Current Implementation Status

### Implemented foundation components

- Settings split into `base`, `development`, `production` and `test`, loaded
  from the environment with strict production validation.
- MySQL configuration (utf8mb4, strict SQL mode, connection health checks).
- Custom user model `authentication.User` with its initial migration.
- JWT authentication: login, refresh and current-user endpoints, with login
  rate limiting; public registration and admin-only user management endpoints.
- Versioned API routing under `/api/v1/`, with each module registering its own
  URLs.
- OpenAPI 3 schema and Swagger UI (drf-spectacular), with JWT **Authorize**
  support. Turned off in production by default.
- Standard response envelope, page-number pagination and a central exception
  handler, plus JSON 404/500 pages.
- Health check endpoint with a database probe.
- Request ID middleware and a log filter that masks sensitive data.
- The public contract for the authentication module (`get_user`,
  `user_exists`, `UserDTO`).
- Ruff, pytest and Import Linter configuration, with architecture tests.

### Verified

- `python manage.py check` passes with development settings.
- `check --deploy` with production settings reports only `W021`.
- `makemigrations --check` reports no changes.
- `pytest`: 74 tests pass.
- `manage.py spectacular --validate --fail-on-warn` produces a valid schema with
  no warnings.
- `ruff check .` and `ruff format --check .` are clean.
- `lint-imports`: 3 contracts kept, 0 broken.

### Pending business requirements

- Clubs, events, memberships, registrations, roles and their permissions.
- User registration, password reset and email verification.
- Logout and token revocation (needs Simple JWT's `token_blacklist` app).

### Known limitations

- Migrations have **not been applied to MySQL**. A MySQL service is running
  locally, but no database or credentials were set up at initialisation, so
  `migrate` must be run once `.env` is configured.
- Login throttling uses the in-process LocMem cache, so limits apply per
  process. A multi-process deployment needs a shared cache backend.
- `requirements/production.txt` does not pin an application server; choose
  gunicorn or uvicorn when the hosting target is decided.
- Static files in production need a web server or CDN; WhiteNoise is not
  included.

### Additional configuration required

1. Create the MySQL database and user ([§6.3](#63-create-the-mysql-database)).
2. Create `.env` from `.env.example` and fill in the `DB_*` values and
   `SECRET_KEY`.
3. Run `python manage.py migrate` and `python manage.py createsuperuser`.
4. For production, set every variable marked as required in
   [§11](#11-environment-configuration).
