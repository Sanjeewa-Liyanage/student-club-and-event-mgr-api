# Login

Send JSON to `POST /api/v1/auth/token/` with a password and exactly one identifier.

```json
{"email": "student101@example.com", "password": "Example-Only-28!x"}
```

```json
{"username": "student101", "password": "Example-Only-28!x"}
```

The `username` field and Django admin login also accept email addresses. An existing
username takes precedence in that field. Use `email` for an explicit case-insensitive
email lookup. Successful login returns `data.access` and `data.refresh`.

# Student registration

Send a public `POST /api/v1/auth/register/` request with `Content-Type: application/json`.

```json
{
  "username": "student101",
  "email": "student101@example.com",
  "password": "Example-Only-28!x",
  "password_confirm": "Example-Only-28!x",
  "profile": {
    "registration_number": "CS-101",
    "full_name": "Sam Silva",
    "faculty": "Computing",
    "degree_programme": "Computer Science",
    "academic_year": 1,
    "phone_number": "0771234567"
  }
}
```

All fields shown are required. The optional top-level fields `first_name` and
`last_name` populate the Django account. The server assigns the `STUDENT` role.

- `201` returns the role and `data.full_name` from `profile.full_name` after both records
  are saved. The same field appears on `/me/` and admin user responses. Accounts
  without a profile use the Django first and last name fields as a fallback.
- `400` reports field errors under `error.details`. Username, email and registration
  number must be unique. Profile errors appear under `error.details.profile`.
- `429` indicates too many registration attempts.

## Permissions for API developers

Import `IsAdmin`, `IsCoordinator`, `IsStudent`, `IsAdminOrCoordinator` and
`IsOwnerOrAdmin` from `modules.authentication.api.permissions`. User management
requires the application role `ADMIN`. Django staff status alone grants no API access
to user management.

`IsOwnerOrAdmin` checks a user object directly or compares the requesting user's ID
with `owner_id` or `user_id`. Call `check_object_permissions` in custom detail views.
Filter list querysets by owner and assign ownership server-side on creation.
