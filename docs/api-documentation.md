# Authentication and user management

The issue #2 routes `/api/auth/register/`, `/api/auth/token/`,
`/api/auth/token/refresh/`, `/api/auth/me/` and `/api/auth/change-password/`
use the same handlers and request bodies as their versioned equivalents.

Resolve relative paths against `/api/v1/auth/`. For protected routes send
`Authorization: Bearer <access>`. Send JSON bodies with `Content-Type: application/json`.

## Google sign-in

Follow the [Google client setup guide](google-sso-setup.md). GET `google/` returns
the public `data.client_id`. An empty value disables the button. POST `google/`
with `{"credential":"<Google ID token>"}`. Google verifies the identity through
the server-side Google Auth library. The API checks the configured audience,
verified email and Google subject. Existing linked users receive the normal
token pair (200). The Next.js session route keeps those tokens in HTTP-only cookies.

For a new identity, 202 returns `data.email` and `data.full_name`. No account
exists at this point. Repeat the POST with the credential and a nested `profile`
using the same six fields as student registration. Success returns 200 and
creates a student with an automatic username and no local password.
The current-user response includes `has_password` to control password settings.
Errors include 400 for invalid profile fields, 401 for rejected credentials,
409 for account conflicts, 429 for throttling and 503 for unavailable verification.

## Password recovery

Run `python manage.py migrate`. Enable Google 2-Step Verification and generate
a [Google App Password](https://myaccount.google.com/apppasswords).
Set `EMAIL_HOST_USER` to the sending Gmail address and `EMAIL_HOST_PASSWORD`
to the app password in the backend's private `.env`. Restart Django.
Gmail SMTP uses STARTTLS on port 587. Keep credentials out of client code.

Both endpoints are public. Send `POST /api/v1/auth/forgot-password/` with

```json
{"email":"student@example.com"}
```

The same 200 response covers eligible, unknown, inactive and cooldown requests.
Missing sender credentials return 503. Delivery runs in a background thread.
Check server logs for delivery failures. Queued email can be lost on restart.
Allow 60 seconds between requests and up to five sends per account per hour.

Verify the latest code with `POST /api/v1/auth/verify-otp/`. Preserve leading zeros.

```json
{"email":"student@example.com","otp":"012345"}
```

HTTP 200 consumes the OTP and returns `{"success":true,"data":{"reset_token":"..."}}`.
Only now show the password form. Keep the token in memory. It expires five minutes
after verification. A newly issued OTP invalidates it. If it expires, start over.

Send `POST /api/v1/auth/reset-password/` with the returned token.

```json
{
  "email":"student@example.com",
  "reset_token":"<reset_token from verification>",
  "new_password":"Example-Only-28!x",
  "new_password_confirm":"Example-Only-28!x"
}
```

Codes expire after ten minutes or five incorrect guesses. Invalid codes and
password validation errors return 400. All three endpoints can return 429 for
excessive requests. A rejected password can be corrected within the five-minute
window. A successful reset consumes the token. Discard previous JWTs and sign in again.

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

PATCH `me/` accepts username and email changes for the authenticated account only. Email changes require current_password and are disabled for Google-linked accounts. Self-deletion is forbidden.

GET `me/` returns the signed-in user's id, username, email, full_name,
date_joined, role, profile_id and profile. The profile contains the six fields in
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
| DELETE | `users/{id}/` | Permanently delete (204) or deactivate if dependent records exist (200) |

The same user routes are available at `/api/users/` and `/api/users/{id}/`.
For reversible deactivation always send PATCH with `{"is_active":false}`.
DELETE rejects self-deletion (403). It preserves accounts with linked records such
as memberships and returns the inactive user with an explanation. A student's own
profile and password recovery state cascade on permanent deletion. A 204 has no body.

## Student profiles

Use `/api/v1/profiles/` or its alias `/api/profiles/`. Send a bearer token.
Get the profile ID from `data.profile_id` on `GET /api/v1/auth/me/` (null if absent).

| Method | Path | Access and result |
|---|---|---|
| GET | `/api/profiles/` | Admin only, paginated list (200) |
| POST | `/api/profiles/` | Student creates own profile or admin selects a student (201) |
| GET | `/api/profiles/{id}/` | Student owner or admin (200) |
| PATCH | `/api/profiles/{id}/` | Student owner or admin, e.g. `{"academic_year":2}` (200) |
| DELETE | `/api/profiles/{id}/` | Admin only for another user, leaves the account intact (200) |

Send the following JSON for POST. Admins must add a numeric `user_id`.

```json
{"registration_number":"ST001","full_name":"Sam Silva","faculty":"Science","degree_programme":"Computing","academic_year":1,"phone_number":"0701234567"}
```

Create, read and update return those fields plus `id` and `user_id` in `data`.
Duplicate profiles and registration numbers, invalid years, and attempts to
change ownership or account fields return 400. Coordinators receive 403.
Students requesting another student's profile receive 404, just like a missing ID.

## Local demo users

Run `python manage.py seed_users` after migrations. It creates `demo_admin1`,
`demo_coordinator1` through `demo_coordinator2`, and `demo_student1` through
`demo_student5` with five profiles. The admin has the application ADMIN role.
Existing matching accounts keep their passwords and data. Conflicts roll back the run.
By default the new accounts have unusable passwords. Run
`python manage.py changepassword demo_admin1` to enable a specific login, or
set the process environment variable `SEED_USERS_PASSWORD` before initial
creation to give all eight accounts a shared local test password.

## Admin account creation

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
