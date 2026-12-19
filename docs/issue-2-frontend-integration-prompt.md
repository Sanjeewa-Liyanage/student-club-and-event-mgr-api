# ClubSync issue #2 — Student profiles and account deletion

Work in the Next.js `clubsync-web` repository. Implement and test this update end to end. Read `AGENTS.md` and the relevant installed Next.js guides before editing. Keep the Django API unchanged. Reuse the existing dashboard, admin workspace, session helpers, Zod schemas and visual style. Preserve login, registration, password recovery, account editing and reversible deactivation.

## Student dashboard

Update `src/lib/access.ts`, `src/lib/users.ts` and the dashboard components. The current user comes from `GET /api/v1/auth/me/`. A typical response is shown below.

```json
{
  "success": true,
  "data": {
    "id": 42,
    "username": "sam",
    "email": "sam@example.com",
    "role": "STUDENT",
    "full_name": "Sam Silva",
    "date_joined": "2026-12-19T09:00:00Z",
    "profile_id": 17,
    "profile": {
      "registration_number": "ST001",
      "full_name": "Sam Silva",
      "faculty": "Computing",
      "degree_programme": "Software Engineering",
      "academic_year": 2,
      "phone_number": "0701234567"
    }
  }
}
```

- Use `full_name.trim() || username` for the signed-in user's display name. Remove reliance on `first_name` and `last_name` from the viewer and its mocks. Preserve those fields for admin account editing where the API still supports them.
- Keep the nullable top-level `profile_id` in the validated viewer. It identifies the profile. The account ID and profile ID can differ. The nested profile contains only the six fields shown.
- When both profile values are null, show **Create profile** for students. Otherwise show the saved values with **Edit profile** and **Delete profile**. If data is inconsistent, refresh the viewer and show a recoverable error instead of guessing an ID.
- Share the profile form with admins. Preserve leading zeros in phone and registration numbers. Require all six fields on creation. Limit registration number to 50 characters, full name to 255, faculty and degree programme to 150 each, and phone to 30. Send academic year as a positive integer. PATCH only changed fields.
- Confirm profile deletion with copy explaining that the login account remains active. After any mutation, refresh the viewer and affected lists, including the greeting and empty state. Never sign out on profile deletion.

## Admin profiles

Add an admin-only **Student profiles** directory linked from the existing admin navigation. Support pagination, viewing, creating for an existing student, editing and deleting. Display a clear empty state. Use the existing student-filtered account directory to select an owner for creation. Handle an existing profile as a validation error. The admin user detail response does not include a profile ID. Use the profile directory's `id` for actions and `user_id` for account links. Do not infer absence from one page of results.

## Server routes and Django contract

Extend `src/lib/session.ts` and `src/lib/access.ts`. Follow the authenticated route pattern in `src/app/api/admin/users/[[...parts]]/route.ts`. The configured Django base already ends in `/api/v1/`. The helper currently inserts `auth/` for every request. Add an allowlisted profiles path alongside auth, keeping existing auth URLs intact. Keep JWTs in server-managed HTTP-only cookies. Never accept a client-supplied upstream URL.

| Same-origin frontend route | Django route | Behaviour |
|---|---|---|
| GET `/api/profiles/` | GET `/api/v1/profiles/` | Admin only. Forward validated page and page_size. Read data array and meta.pagination. |
| POST `/api/profiles/` | POST `/api/v1/profiles/` | Student sends the six flat fields. Admin adds numeric user_id. Expect 201. |
| GET `/api/profiles/{id}/` | GET `/api/v1/profiles/{id}/` | Owner or admin. Expect 200. |
| PATCH `/api/profiles/{id}/` | PATCH `/api/v1/profiles/{id}/` | Owner or admin. Send a nonempty subset of the six fields. Expect 200. |
| DELETE `/api/profiles/{id}/` | DELETE `/api/v1/profiles/{id}/` | Owner or admin. Expect 200 with success, null data and a message. |

Use the frontend's existing trailing-slash convention for browser requests. Keep Django's trailing slashes. Successful profile reads and writes return the six fields plus numeric `id` and `user_id` in `data`. Validate responses and restrict null-data success to operations that support it.

## Account deletion

Keep **Deactivate account** reversible using Django PATCH with `{"is_active":false}`. Preserve reactivation. The existing Next.js DELETE handler deliberately maps to PATCH. Give **Delete account** a separate explicit admin action, such as POST `/api/admin/users/{id}/delete`, so existing clients cannot trigger permanent deletion accidentally.

1. Hide deletion for the signed-in admin and reject self-deletion server-side. Require confirmation naming the target and explaining both possible outcomes. Cancel must send no request.
2. On confirmation send Django DELETE `/api/v1/auth/users/{id}/` without a body. Let Django decide the outcome. Never infer dependencies from the visible profile or issue a second delete.
3. **204** means permanently deleted. Handle it before JSON parsing or envelope validation. Return a bodyless 204 from Next.js. Remove the account from the directory, navigate away from its detail screen and show a deletion confirmation.
4. **200** means dependent records were found. Validate that the returned account matches the target and has `is_active: false`. Keep it visible, refresh the directory and explain that the account was deactivated because linked records exist. Offer reactivation. Never report permanent deletion for this outcome.

## Ownership, privacy and errors

- Enforce authorization on the server for every route using the current viewer. Students may act only on their own profile. Reject student-supplied owner IDs, ownership changes, role/status fields and unknown write fields. Block coordinators from profile endpoints and hide profile management controls. Never load the directory for a student or coordinator.
- Reuse CSRF and origin checks for all mutations, including bodyless DELETE. Preserve token refresh and session expiry handling. Mark responses private and no-store. Keep personal details and credentials out of URLs, logs, analytics and persistent browser storage.
- Show field errors from `error.details`, including duplicate registration numbers and invalid user selections. Handle 401, 403, 404, 429 and unavailable services. Avoid revealing whether another student's profile exists. Preserve form input on recoverable errors. Prevent double submission and provide accessible labels, focus management and keyboard-friendly confirmation dialogs.

## Verification and handoff

Extend `tests/session.spec.ts` and the mock Django server. Its current mock handles auth paths. Ensure profile requests reach the sibling profiles path. Test desktop and mobile, different account and profile IDs, full-name-only viewers, missing profiles, owner CRUD, admin pagination and CRUD, coordinator denial, forged owner and role fields, duplicate registration numbers, missing CSRF, cancel and self-delete protection, reversible deactivation, and both 200 and bodyless 204 account deletion. Verify exact upstream methods, paths and payloads. Confirm profile deletion preserves login.

The backend command `python manage.py seed_users` is optional for an isolated development database. It creates one admin, two coordinators and five students with profiles. Set `SEED_USERS_PASSWORD` before first creation for usable test passwords. Repeating the command preserves existing credentials. Keep seeding and passwords out of the frontend. Do not modify real accounts during testing.

Run lint, TypeScript checks, Playwright and a production build. Report changed files, test results and any remaining gaps. Identify which checks used mocks and which used live Django. The actual club membership module is pending, so describe any simulated dependency test accurately.
