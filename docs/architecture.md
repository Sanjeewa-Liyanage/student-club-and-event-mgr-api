# Architecture

This document describes the architecture of the backend as it is implemented
today and the rules that every future change must follow.

- [1. Style](#1-style)
- [2. Top-level packages and dependency direction](#2-top-level-packages-and-dependency-direction)
- [3. Business modules](#3-business-modules)
- [4. Module boundaries and contracts](#4-module-boundaries-and-contracts)
- [5. Request processing flow](#5-request-processing-flow)
- [6. Data ownership](#6-data-ownership)
- [7. Authentication and authorisation](#7-authentication-and-authorisation)
- [8. Error handling and response format](#8-error-handling-and-response-format)
- [9. Configuration](#9-configuration)
- [10. Enforcement](#10-enforcement)
- [11. Decisions and trade-offs](#11-decisions-and-trade-offs)

---

## 1. Style

**Feature-based modular monolith** with **explicit module contracts** and the
**service layer pattern**.

- **One deployable unit.** A single Django project, a single process type, a
  single MySQL database. No microservices, brokers or distributed infrastructure.
- **Feature-based modules.** Code is grouped by business capability
  (`modules/<feature>/`), not by technical type. There is no global `models/`
  or `services/` directory.
- **Explicit contracts.** A module's internals are private. Other modules talk to
  it only through `modules/<feature>/api/` — typed functions returning
  dataclass DTOs.
- **Service layer.** Business rules live in services (writes) and selectors
  (reads). Views are thin HTTP adapters.

## 2. Top-level packages and dependency direction

```mermaid
flowchart TD
    config["config<br/><small>settings, root URLs, WSGI/ASGI, health check</small>"]
    modules["modules<br/><small>business modules (Django apps)</small>"]
    integration["integration<br/><small>email, storage, third-party APIs</small>"]
    infrastructure["infrastructure<br/><small>security, database, middleware, logging, caching</small>"]
    shared["shared<br/><small>exceptions, responses, enums, constants, utils</small>"]

    config --> modules
    config --> infrastructure
    modules --> integration
    modules --> infrastructure
    modules --> shared
    integration --> infrastructure
    integration --> shared
    infrastructure --> shared
```

Arrows mean "may import". Dependencies only point **downwards**:

| Layer | May import | Must never import |
|---|---|---|
| `config` | everything | — |
| `modules` | `integration`, `infrastructure`, `shared`, other modules' `api` | `config`, other modules' internals |
| `integration` | `infrastructure`, `shared` | `modules`, `config` |
| `infrastructure` | `shared` | `modules`, `integration`, `config` |
| `shared` | Django / DRF only | any project package |

`config` is the composition root: it wires modules into `INSTALLED_APPS` and
the URL tree, and selects infrastructure (logging, database, security guards).

## 3. Business modules

Each business module is an independent Django app:

```
modules/<feature>/
├── apps.py            AppConfig (label = <feature>)
├── admin.py           Django admin registrations
├── urls.py            Module routes, mounted by config/urls.py
├── views/             HTTP adapters (thin)
├── serializers/       request.py (input validation) / response.py (output shape)
├── services/          Business operations, writes, transactions
├── selectors/         Reads and queries
├── models/            ORM models (re-exported from models/__init__.py)
├── api/               PUBLIC: contracts.py, dto.py, events.py
├── permissions/       Module-specific DRF permission classes
├── validators/        Module-specific validation rules
├── exceptions/        Module-specific exceptions (subclass shared.exceptions)
├── migrations/
└── tests/             test_models / services / selectors / views / contracts
```

Files are created only when the module needs them (for example, the
`authentication` module has no `api/events.py` because it publishes no events).

### Layer responsibilities inside a module

| Layer | Does | Does not |
|---|---|---|
| View | Parse/validate via serializer, check permissions, call a service or selector, return a response | Business rules, ORM queries beyond a selector call |
| Request serializer | Shape and type validation of HTTP input | Multi-step workflows, writes to other models |
| Service | Business rules, writes, `transaction.atomic()`, calls to other modules' contracts | Touch `request`/`Response` objects |
| Selector | ORM reads, filtering, `select_related`/`prefetch_related` | Writes, side effects |
| Model | Fields, relationships, constraints, model-level validation | Cross-module workflows |
| Response serializer | Convert models/DTOs to JSON | Queries that cause N+1 (prefetch in the selector instead) |
| `api/contracts.py` | Expose a stable, typed surface to other modules | Return ORM instances or QuerySets |

There is **no repository layer**: selectors and services use the Django ORM
directly. A repository abstraction would duplicate the ORM without a concrete
requirement (e.g. multiple storage back-ends) to justify it.

## 4. Module boundaries and contracts

```mermaid
flowchart LR
    subgraph A["modules/club (example)"]
        AS[services] --> AC
        AC["api/contracts.py"]
    end
    subgraph B["modules/authentication"]
        BC["api/contracts.py"] --> BSel[selectors]
        BSel --> BM[(models)]
        BC --> BDTO["api/dto.py<br/>UserDTO"]
    end
    AS -- "get_user(user_id) → UserDTO" --> BC
    AS -. "✗ from modules.authentication.models import User" .-> BM
```

Rules:

1. A module may import **anything of its own**.
2. A module may import **only `modules.<other>.api`** from another module.
3. Contracts return **DTOs or primitives**, never model instances or QuerySets.
   DTOs are frozen dataclasses (`@dataclass(frozen=True, slots=True)`).
4. Module dependencies must form a **directed acyclic graph**. If two modules
   need each other, extract the shared concept or invert the dependency with
   an event (`api/events.py`) consumed by the dependent module.
5. Modules never call each other over HTTP.

### Inter-module call flow

```mermaid
sequenceDiagram
    participant S as Module A service
    participant C as Module B api/contracts.py
    participant Q as Module B selector/service
    participant DB as Database
    S->>C: get_user(user_id)
    C->>Q: user_selector.get_user_by_id(user_id)
    Q->>DB: SELECT ...
    DB-->>Q: row
    Q-->>C: User (ORM, stays inside module B)
    C-->>S: UserDTO (immutable, ORM-free)
```

### Cross-module database relationships

Avoid them where an ID reference is sufficient. When a real foreign key is
required (e.g. a future module referencing the user), use a **lazy string
reference** and document the dependency in that module's `__init__.py`:

```python
from django.conf import settings
from django.db import models


class Membership(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
```

The owning module still reads user data only through
`modules.authentication.api.contracts`.

## 5. Request processing flow

### Write (command) path

```mermaid
flowchart TD
    C[Client] --> U[URL routing<br/>config/urls.py → module urls.py]
    U --> MW[Middleware<br/>RequestID, CORS, Security]
    MW --> V[View<br/>authentication + permissions]
    V --> RS[Request serializer<br/>is_valid raise_exception=True]
    RS --> S[Service<br/>business rules, transaction.atomic]
    S --> O[Django ORM / Model]
    O --> DB[(MySQL)]
    S -- result --> V
    V --> R[success_response envelope]
```

### Read (query) path

```mermaid
flowchart TD
    C[Client] --> V[View]
    V --> SEL[Selector<br/>ORM query, select_related / prefetch_related]
    SEL --> O[Django ORM]
    O --> DB[(MySQL)]
    SEL --> RS[Response serializer]
    RS --> R[HTTP response<br/>success envelope / paginated envelope]
```

Any exception raised along either path is handled by
`shared.exceptions.handlers.api_exception_handler` (see §8).

## 6. Data ownership

- Each module owns its tables (`<app_label>_<model>`). Only that module's
  services write to them and only its selectors read them.
- The database is shared physically but **partitioned logically** by module.
- Other modules obtain data through contracts and hold references by ID.
- The `authentication` module owns `authentication_user`.

## 7. Authentication and authorisation

| Concern | Where | Notes |
|---|---|---|
| Identity (user model) | `modules.authentication.models.User` | Extends `AbstractUser`; `AUTH_USER_MODEL = "authentication.User"` |
| Password hashing | Django (`PBKDF2PasswordHasher`) | Validators in `AUTH_PASSWORD_VALIDATORS` |
| Token issuance / refresh | `modules.authentication.services.token_service` | Simple JWT `RefreshToken`; inactive users rejected at login *and* refresh |
| Request authentication | `JWTAuthentication` (DRF default) | `Authorization: Bearer <access>` |
| Default authorisation | `IsAuthenticated` (DRF default) | Endpoints opt out explicitly with `AllowAny` |
| Business authorisation | Each module's `permissions/` | None defined yet — no roles exist in the requirements |
| Brute-force mitigation | `ScopedRateThrottle` scope `auth_login` | Rate from `AUTH_LOGIN_THROTTLE_RATE` |

Identity is centralised; **who may do what** to clubs, events, etc. is decided
by the module that owns those resources.

## 8. Error handling and response format

Success:

```json
{ "success": true, "data": { ... }, "message": "optional" }
```

Paginated success (`StandardPagination`, `?page=&page_size=`, max 100):

```json
{ "success": true, "data": [ ... ],
  "meta": { "pagination": { "count": 42, "page": 1, "page_size": 20,
                            "total_pages": 3, "next": "...", "previous": null } } }
```

Error:

```json
{ "success": false,
  "error": { "code": "validation_error", "message": "Invalid input.",
             "details": { "username": ["This field is required."] } } }
```

- Services raise `shared.exceptions.ApplicationError` subclasses
  (`ValidationFailedError` 400, `AuthenticationFailedError` 401,
  `PermissionDeniedError` 403, `NotFoundError` 404, `ConflictError` 409) or
  module-specific subclasses of them.
- DRF exceptions are mapped to the same envelope with codes from
  `shared.enums.ErrorCode`.
- Unexpected exceptions are logged server-side and returned as a generic
  `500 server_error` — no stack traces, SQL or exception text reach the client.
- Non-DRF 404/500 responses (`handler404` / `handler500`) also return JSON.

## 9. Configuration

```
config/settings/
├── base.py         common: apps, middleware, DRF, JWT, CORS, i18n, security headers, logging
├── development.py  DEBUG from env, MySQL (lenient), dev CORS, browsable API, console email
├── production.py   DEBUG=False, strict env validation, HTTPS/HSTS, secure cookies
└── test.py         in-memory SQLite (or MySQL test_<DB_NAME>), fast hasher
```

- `config/env.py` loads `.env` without overriding real environment variables.
- Production uses `infrastructure.security.checks` to reject missing or
  placeholder `SECRET_KEY`, empty/wildcard `ALLOWED_HOSTS` and
  `CORS_ALLOWED_ORIGINS`; `infrastructure.database.config` rejects missing DB
  credentials. Each failure is an `ImproperlyConfigured` at startup.
- `wsgi.py`/`asgi.py` default to **production**; `manage.py` defaults to
  **development**; pytest forces **test** via `--ds` (which overrides any
  `DJANGO_SETTINGS_MODULE` in the shell).

## 10. Enforcement

| Mechanism | What it checks |
|---|---|
| `.importlinter` — `layers` | `config > modules > integration > infrastructure > shared` |
| `.importlinter` — `acyclic_siblings` | No cycles between `modules.*` |
| `.importlinter` — `protected` (one per module) | A module's internals are imported only by that module |
| `tests/architecture/test_module_boundaries.py` | AST scan of every import: cross-module internals, layer direction, module cycles, required module files, every module registered in `INSTALLED_APPS` and protected in `.importlinter`; also runs `lint-imports` |
| Ruff | Style, imports, bugbear, bandit security rules, Django rules |

## 11. Decisions and trade-offs

| Decision | Rationale |
|---|---|
| Modular monolith, not microservices | One team, one database, early stage: module boundaries give most of the isolation benefit without network, deployment or consistency costs. Modules can be extracted later because they already talk through contracts. |
| Custom user model from day one | Swapping `AUTH_USER_MODEL` after the first migration is painful. The model is currently identical to `AbstractUser`; no fields were invented. |
| Username login (not email) | No requirement specifies otherwise; this is Django's default. Change it in `models/user.py` before production data exists if required. |
| JWT in `Authorization` header, no cookies | Stateless API for a separate frontend; `CORS_ALLOW_CREDENTIALS=False`. |
| Refresh rotation / blacklist disabled | Requires the `token_blacklist` app and a logout requirement; add when logout/revocation is specified. |
| Login wrapped in a service instead of Simple JWT's view | Consistent response envelope, testable HTTP-free logic, and inactive-user checks on refresh. |
| SQLite in-memory for tests by default | Tests can never touch a real database and run without MySQL. `TEST_USE_MYSQL=True` runs the suite on MySQL (`test_<DB_NAME>`) for engine-specific checks. |
| LocMem cache, no Redis/Celery | No requirement yet. Note: throttling state is per process. |
| No repository layer | The ORM already is a data-mapper; selectors keep query logic organised. |
