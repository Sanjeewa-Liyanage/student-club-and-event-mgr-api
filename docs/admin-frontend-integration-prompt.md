# Build the admin user management frontend

Implement the admin area in the existing Student Club and Event Manager frontend. Inspect its routing, components, session handlers and tests first. Reuse the landing page's visual identity, existing framework and authentication flow. Preserve the student dashboard and public pages. Deliver working screens, API integration and tests. Keep the Django API unchanged.

## Entry and access

Use the existing login page for everyone. Add a “Manage users” link to the dashboard for authorized users. Use /admin/users as the main admin workspace and redirect the frontend /admin route there if available. Keep Django's own /admin/ on the backend origin separate.

Read data.role and data.id from GET auth/me/ on the server. Show admin navigation only for ADMIN. Django checks each operation. Never infer application roles from Django staff flags.

Redirect signed-out visitors to login with a validated local return path. On 403 hide the link or show an access-denied screen with “Return to dashboard”. Keep the session intact. On network errors show a retry action. Never render or cache private rows before authorization succeeds.

## User experience

- Use a compact admin layout with the existing brand, Users navigation, a dashboard link and the signed-in account menu. Keep sign-out available. Use the existing palette, typography and spacing. Avoid unrelated dashboard widgets or links to unfinished modules.
- Make “Users” the page title and show the total from meta.pagination.count. Show full name, username, email, role, account status, last login and row actions. Use username when full_name is blank, “Never” for null last_login and localized dates. Use text labels alongside status colors. Do not calculate system-wide role or activity totals from one page.
- Use a desktop table and readable stacked rows on mobile. Include loading, empty, failure and retry states. Keep page and page_size in the URL. Offer 20, 50 and 100 rows. Preserve pagination when returning from a detail page. Debounce server-side search by username, email or full name. Add role and active status filters. Omit unset parameters, reset to page 1 on changes and ignore stale responses.
- Open /admin/users/{id} from a row. Fetch fresh details by ID and show email, names, role, account status, Django staff access, joined date and last login. Support deep linking and browser Back. Provide a focused edit form and a separate account access section.
- Allow edits to email, first_name and last_name. Label these as account fields. The read-only full_name comes from the student profile when present, so changing account names may leave it unchanged. Display the saved API result. Submit only changed fields and disable Save until a change is valid. Show duplicate email errors beside the email input.
- Use a role selector and confirm role changes before PATCH. Disable self-demotion in the UI. Present is_staff as a separate “Django staff access” setting. Explain that it controls eligibility to enter Django admin and does not assign the application ADMIN role. Require confirmation before changing staff access. Avoid changing the current user's own staff or active status through this UI.
- For an active account show “Deactivate account”. Confirm with the target username and explain that login will be blocked and records retained. For an inactive account show “Reactivate account”. Disable repeated submissions, show success only after the API confirms it, and refresh both list and detail views. Keep the account in the list. Do not offer permanent deletion.
- Ensure keyboard navigation, visible focus, associated labels, focus restoration after dialogs, and accessible success and error announcements.

## Session and API integration

Reuse the same-origin backend-for-frontend (BFF) from the main frontend integration prompt. If missing, implement the shared session layer first. Use server-only DJANGO_API_BASE_URL=http://127.0.0.1:8000/api/v1/. Preserve trailing slashes on Django requests.

Keep access and refresh JWTs in server-set HttpOnly, SameSite=Lax, host-only cookies with Secure in production. Never expose JWTs to client JavaScript, browser storage, HTML, JSON responses or logs. Read the access cookie on the server and attach the bearer header upstream. Use private, no-store responses. Reuse CSRF protection and trusted-origin checks for mutations. Validate positive integer IDs and pagination bounds, allowlist methods and PATCH keys, and never proxy arbitrary URLs or browser-supplied authorization headers.

| Frontend server route | Django route relative to API base | Result |
|---|---|---|
| POST /api/admin/users | POST auth/users/ | 201 with created account |
| GET /api/admin/users?page=1&page_size=20 | GET auth/users/?page=1&page_size=20 | 200 with data array and meta.pagination |
| GET /api/admin/users/{id} | GET auth/users/{id}/ | 200 with data object |
| PATCH /api/admin/users/{id} | PATCH auth/users/{id}/ | 200 with updated data object |
| DELETE /api/admin/users/{id} | DELETE auth/users/{id}/ | 200 with deactivated data object and message |

Forward search, role and is_active as well as pagination parameters. The list uses meta.pagination fields count, page, page_size, total_pages, next and previous. Default page size is 20 and maximum is 100. Build same-origin navigation from page numbers. Do not follow absolute Django links in the browser.

Example detail response

```json
{
  "success": true,
  "data": {
    "id": 2,
    "username": "student101",
    "role": "STUDENT",
    "email": "student101@example.com",
    "full_name": "Sam Silva",
    "first_name": "",
    "last_name": "",
    "is_active": true,
    "is_staff": false,
    "date_joined": "2026-12-19T03:03:35+05:30",
    "last_login": null
  }
}
```

Example account edit

```json
{"email":"sam@example.com","first_name":"Sam","last_name":"Silva"}
```

Reactivate with PATCH and `{"is_active":true}`. Change Django staff access with a separate PATCH such as `{"is_staff":true}`. Use DELETE without a body to deactivate. The application roles are ADMIN, COORDINATOR and STUDENT. Add a create account form. POST username, email, password, password_confirm and role, with optional first_name, last_name and is_active. Require the registration profile for STUDENT only. Send role changes separately with PATCH. Preserve existing profile data. Test all roles and combined filters. Do not implement profile editing, admin password resets or bulk operations.

Handle error.code, error.message and error.details. Map 400 to field errors. On 401 use the shared refresh flow and retry once, then clear an invalid session. Never replay a mutation after an ambiguous network failure. Handle 403 without refreshing, 404 with a link back to the list, 429 with retry guidance, and 5xx with a recoverable error.

## Verification and delivery

Test signed-out direct navigation, student and coordinator denial, admin access, pagination, a missing user, null last login, duplicate email, name fallback, cancellation and confirmation, staff changes, deactivation and reactivation. Verify the current account cannot be disabled through the UI. Check expired access, failed refresh, CSRF rejection and logout followed by browser Back. Test at mobile and desktop widths. Use disposable accounts for mutation tests.

Run the repository's build, lint, type checks and tests. Report changed files, setup commands, routes and results. Clearly distinguish mocked checks from live Django integration and list any remaining limitations.
