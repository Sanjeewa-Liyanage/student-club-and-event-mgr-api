# Integrate Phase 1 authentication, role-based access and user management

Work in the frontend repository. Implement the changes, run the available checks and report results. Inspect existing routes, API clients, session handling, forms, components and tests before editing. Reuse the current stack and visual language. Preserve the landing page, registration, login and existing navigation. Extend the current authentication flow without adding a second session system. Keep the Django backend unchanged.

## Access rules

Create a single typed permission map and a shared server-side authorization helper. Use the current account returned by GET auth/me/ to evaluate permissions. The role values are exactly ADMIN, COORDINATOR and STUDENT. Give each role only the capabilities listed here.

| Capability | ADMIN | COORDINATOR | STUDENT |
|---|---|---|---|
| View own dashboard, account and available profile | Yes | Yes | Yes |
| Change own password and sign out | Yes | Yes | Yes |
| List, search, filter and inspect other users | Yes | No | No |
| Create users and edit account details | Yes | No | No |
| Change roles, staff access and active status | Yes | No | No |

- Use data.role and data.id from the authenticated server request. Never infer application permissions from is_staff, username, an editable cookie, local storage or a client-supplied role. Deny protected capabilities for missing or unknown roles. Keep sign-out available.
- Apply the same permissions to navigation, page loaders, server actions and every frontend API handler. Guard direct URLs before rendering protected content. Django remains the final authority for each operation. Never fetch the users list to determine the caller's role.
- Keep /dashboard available to all three roles. Add “Manage users” only for ADMIN. Guard /admin, /admin/users, /admin/users/new and /admin/users/{id}. Keep the frontend admin workspace separate from Django's admin site.
- Verify the current user on protected server requests. Deduplicate within a request only. Revalidate after role or status changes and when returning to a protected page. If access is revoked, remove stale user rows, close protected dialogs and show the appropriate signed-out or forbidden state.
- Redirect signed-out visitors to /login with a safe local return path. For authenticated visitors without permission, return 403 from handlers and show an access-denied page linking to /dashboard. Do not sign them out on 403.

## Session and API contract

Use the existing same-origin backend-for-frontend (BFF). If the project is browser-only, add a minimal same-origin server layer for cookies and protected requests. Set server-only DJANGO_API_BASE_URL=http://127.0.0.1:8000/api/v1/ locally. Preserve Django trailing slashes. Adapt the suggested frontend route names to existing conventions.

| Browser to frontend server | Frontend server to Django | Access |
|---|---|---|
| POST /api/session/login | POST auth/token/ | Public |
| POST /api/session/register | POST auth/register/ | Public student registration |
| POST /api/session/refresh | POST auth/token/refresh/ | Refresh cookie |
| GET /api/session/me | GET auth/me/ | Signed in |
| POST /api/session/change-password | POST auth/change-password/ | Signed in |
| POST /api/session/logout | Clear local cookies | Current session |
| GET /api/admin/users | GET auth/users/ | ADMIN |
| POST /api/admin/users | POST auth/users/ | ADMIN |
| GET /api/admin/users/{id} | GET auth/users/{id}/ | ADMIN |
| PATCH /api/admin/users/{id} | PATCH auth/users/{id}/ | ADMIN |
| DELETE /api/admin/users/{id} | DELETE auth/users/{id}/ | ADMIN |

1. Login accepts username or email and password. Send one identifier only. The username field accepts either value. On success read data.access and data.refresh server-side, set separate host-only HttpOnly cookies with SameSite=Lax, Path=/ and Secure in production, then fetch the current account. Bound cookie lifetimes to token expiration. Never expose JWTs to browser JavaScript, client JSON, logs, URLs or browser storage.
2. Forward the access token as Authorization: Bearer on the server. Use fixed upstream paths, validated positive IDs, allowed query parameters and per-operation body allowlists. Never forward arbitrary authorization headers. Use no-store for private responses and CSRF protection with trusted-origin checks for mutations.
3. For expired access, coordinate one refresh per session. POST the refresh cookie as the refresh field and retry the rejected request once. Do not extend an unchanged refresh token's expiry. Never refresh recursively or retry a mutation after an ambiguous network failure. On invalid refresh, clear the session and require login. Clear user-specific caches on logout.
4. Parse successful results from data. Handle error.code, error.message and error.details including nested profile errors. Show inline 400 errors, a useful 404, retry guidance on 429 and a recoverable state for network or server failures.

## Build the screens

### Dashboard and account security

Render full_name with username fallback, email, role and date_joined from GET auth/me/. The response also contains id, first_name, last_name and nullable profile. Show the six read-only profile fields below when present. Missing profiles are valid. Never use the presence of a profile to grant access.

Add /account/change-password for all signed-in roles. Provide current, new and confirm password inputs, visibility controls and correct autocomplete attributes. Validate confirmation locally and send the following JSON.

```json
{
  "old_password": "<current password>",
  "new_password": "<new password>",
  "new_password_confirm": "<repeat new password>"
}
```

On 400 keep the session and show the relevant field error. On 200 the response has null data and previous access and refresh tokens are invalid. Clear both cookies and private caches immediately. Redirect to login with “Password changed. Sign in again.” Do not attempt a refresh.

### Admin user directory

Show a responsive table with name, username, email, role, status, last login and row actions. Show “Never” for null last_login. Include a Create user button, accessible status labels, loading state, empty results, clear filters and retry. Use compact cards on small screens.

Debounce search by username, email or full name. Add a role selector and All / Active / Inactive status filter. Send filters to Django before pagination. Keep the query in the URL, omit unset values, preserve false, reset page to 1 on changes and ignore stale responses.

```http
GET /api/admin/users?search=sam&role=STUDENT&is_active=false&page=1&page_size=20
```

Read rows from data and totals from meta.pagination with count, page, page_size, total_pages, next and previous. Default to 20 rows, maximum 100. Build same-origin page links. Keep filters and pagination when returning from details.

### Create account

Build one admin form for all three roles. Require username, email, password, password_confirm and role. Allow first_name, last_name and is_active (default true). For STUDENT require the following nested profile. For ADMIN and COORDINATOR omit profile entirely, including stale hidden fields after switching roles.

```json
{
  "username": "student101",
  "email": "student101@example.com",
  "password": "<initial password>",
  "password_confirm": "<repeat initial password>",
  "role": "STUDENT",
  "is_active": true,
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

Keep phone numbers as strings and academic_year as a positive integer. Preserve full_name intact. Public registration uses the same student body without role or is_active. Never include is_superuser or is_staff in account creation. On 201 clear passwords, refresh the directory and open the new account. Keep the administrator signed in.

### User details and updates

Fetch the selected account by ID. Show id, username, role, email, full_name, first_name, last_name, is_active, is_staff, date_joined and last_login. The admin detail endpoint does not provide a nested student profile.

- PATCH only changed fields from email, first_name, last_name, role, is_active and is_staff. Keep username and full_name read-only. Account name edits may leave a profile-based full_name unchanged.
- Confirm role changes with the target username and old and new roles. Example body `{"role":"COORDINATOR"}`. Role changes preserve profiles and do not automatically create a missing student profile.
- Treat Django staff access as a separate confirmed action. Keep role and staff toggles independent. Prevent self-demotion, self-deactivation and self-staff changes in the UI and frontend server handlers using the authenticated ID. Document these as frontend safeguards.
- Confirm “Deactivate account” and send DELETE without a body. A 200 returns the deactivated account. Keep the row visible when filters allow. Reactivate with PATCH `{"is_active":true}`. Never label deactivation as permanent deletion.
- Disable duplicate submissions and refresh the affected data after successful writes. Do not add profile CRUD, admin password resets or unsupported bulk actions.

## Verify and deliver

Test each role through navigation, direct URL entry and direct BFF calls. Include a coordinator with is_staff=true who must be denied admin access, and an ADMIN with is_staff=false who must be allowed. Test role changes mid-session, null profiles, duplicate registration and email errors, all three account types, combined filters with is_active=false, pagination, confirmation cancellation, deactivation and reactivation. Verify wrong-password errors, token invalidation, CSRF rejection, expired sessions and browser Back after logout. Use disposable accounts.

Run build, type checks, lint and tests. Report changed files, setup commands, checks performed and any remaining gaps. Distinguish mocked tests from live Django integration. Do not change Django or use production accounts.
