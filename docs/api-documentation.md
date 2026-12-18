# Authentication and user management

Resolve relative paths against `/api/v1/auth/`. For protected routes send
`Authorization: Bearer <access>`. Send JSON bodies with `Content-Type: application/json`.

## Login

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

POST `token/refresh/` with `{"refresh":"<refresh>"}` returns a new access token
and the existing refresh token. Expired or invalid tokens return 401.

## Current account and password

GET `me/` returns the signed-in user's id, username, email, full_name, first_name,
last_name, date_joined, role and profile. The profile contains the six fields in
the registration example below, or null if the account has no student profile.

POST `change-password/` with the current access token and this JSON body.

```json
{
  "old_password": "<current password>",
  "new_password": "<new password>",
  "new_password_confirm": "<repeat new password>"
}
```

Confirmation is optional. The new password must differ from the old one and pass
Django validation. A wrong current password or invalid replacement returns 400.
Success returns 200 with null data. Clear session cookies and sign in again.
Previously issued access and refresh tokens are invalid after a password change.
Tokens issued before the password revocation check was enabled also require a fresh login.

## Admin accounts API

All `users/` operations require an active ADMIN. Missing or invalid tokens return
401. Other roles receive 403. Unknown user IDs return 404.

| Method | Path | Behavior |
|---|---|---|
| GET | `users/?search=sam&role=STUDENT&is_active=true&page=1&page_size=20` | Paginated search |
| POST | `users/` | Create an account (201) |
| GET | `users/{id}/` | Read an account |
| PATCH | `users/{id}/` | Update selected fields, e.g. `{"role":"COORDINATOR","is_active":true}` |
| DELETE | `users/{id}/` | Deactivate and return the account (200) |

Search matches username, email, student full name or joined first and last names
using case-insensitive substrings. Omit unused filters. Filters combine before
pagination. The response includes a data array and meta.pagination with count,
page, page_size, total_pages, next and previous. Page size defaults to 20 (max 100).

Example admin creation request for a coordinator

```json
{
  "username": "coordinator101",
  "email": "coordinator101@example.com",
  "role": "COORDINATOR",
  "password": "<initial password>",
  "password_confirm": "<repeat initial password>",
  "first_name": "Sam",
  "last_name": "Silva",
  "is_active": true
}
```

Role is required. Use ADMIN or COORDINATOR without a profile. For STUDENT add
`"role":"STUDENT"` to the registration example below. Names are optional and
is_active defaults to true. Creation never grants Django staff or superuser flags.
PATCH supports role, is_active, email, first_name, last_name and is_staff.
Role changes preserve existing profile data and never create a profile automatically.

## Postman

Import [the local collection](student-club.postman_collection.json) and set
adminUsername and adminPassword locally. Run in order against a disposable database.
Each run creates one student whose password is changed and account deactivated,
plus three inactive accounts with generated passwords. The managed student is
reassigned to COORDINATOR. These records remain after the run.

## Student registration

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
