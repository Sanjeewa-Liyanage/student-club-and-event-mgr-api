# Build the Student Club and Event Manager frontend

Implement a responsive public landing page, student registration, login and an authenticated dashboard in this frontend repository. Inspect its framework, routing, design system and tests first. Reuse existing conventions. For a new project, use Next.js App Router, TypeScript and Tailwind CSS. Deliver working code, tests, an environment example and local run instructions. Run the build, type checks and tests, then report results and any unverified integration steps.

## Public experience

- Build / with a compact header, a campus-inspired wordmark, How it works, Sign in and Create account. Use a warm ivory background, dark teal typography, coral accents and an original illustration of campus club activities. Make the hero headline “Find your people on campus.” Add a short introduction and a prominent “Create a student account” button linking to /register. Link Sign in to /login.
- Below the hero, explain discovering clubs, joining activities and tracking events in three short sections. Clearly mark any sample events as previews. There are no live club or event endpoints yet. Avoid invented statistics, fake testimonials or inactive buttons. Signed-in visitors should see “Open dashboard”.
- Design for mobile and desktop with keyboard navigation, visible focus, semantic labels, readable contrast, reduced motion and accessible inline errors. Include loading and retry states.
- Build /login with a single “Email or username” input, password visibility toggle, password manager autocomplete and a registration link. Use /register for account and student profile details. Preserve non-sensitive inputs after validation errors. Disable duplicate submissions. Send successful registrations to login with a success message. Registration does not issue tokens.
- Protect /dashboard server-side. Show the current user's full_name with username as fallback, email and a sign-out action. Never infer an application role from is_staff, the login identifier or browser state. Use data.role from /me/ for navigation and display data.profile when available. Do not invent password recovery or profile editing endpoints.

For the admin user management area, follow the [admin integration prompt](admin-frontend-integration-prompt.md).

## Authentication architecture

Use a same-origin backend-for-frontend (BFF). For Next.js, implement server route handlers. For a static SPA, add a small companion server behind the same origin. Browser JavaScript cannot set HttpOnly cookies. Keep Django's existing bearer-token API unchanged.

1. Configure server-only DJANGO_API_BASE_URL=http://127.0.0.1:8000/api/v1/ for local development. Browser requests go to same-origin /api/session/* handlers. Allowlist upstream paths and methods. Never accept an arbitrary upstream URL or trust a browser-supplied Authorization header.
2. Implement POST /api/session/login. Forward the credentials to Django on the server. Extract data.access and data.refresh from a successful response. Set separate host-only HttpOnly cookies using Set-Cookie, Secure in production, SameSite=Lax, Path=/ and no Domain. Prefer __Host- names over HTTPS. Allow non-Secure cookies only for local HTTP development. Bound each cookie lifetime to the remaining token lifetime. The defaults are 15 minutes for access and 1 day for refresh. Never extend an unchanged refresh token's expiration.
3. Return only sanitized success or user data to the browser. Never expose either JWT in client JSON, HTML, JavaScript state, localStorage, sessionStorage, readable cookies, logs, analytics or URLs. Use Cache-Control: no-store for session and personalized responses. Never cache one user's data for another.
4. Implement POST /api/session/register and GET /api/session/me. For protected requests read the access cookie server-side and send Authorization: Bearer <access> to Django. Verify the session against /auth/me/ before serving protected data. Cookie presence alone is insufficient. Ensure redirects accept only safe internal destinations.
5. Implement POST /api/session/refresh. When access expires or a protected request returns 401, refresh server-side with the refresh cookie and retry once. Deduplicate concurrent refreshes per session. Propagate updated cookies to the browser even when the request began during server rendering. Never retry login, registration or refresh recursively. Clear invalid or expired sessions and redirect to login. Treat 403 as denied access and network/5xx failures as recoverable errors.
6. Implement POST /api/session/logout. Expire both cookies with matching paths and attributes, clear user-specific client caches and return to /. The backend has no revocation endpoint, so describe logout as local session removal. Never claim server-side token revocation.
7. Protect all state-changing routes including login, registration, refresh and logout with framework-supported CSRF defenses or a validated CSRF token, plus trusted Origin checks. Require JSON for JSON endpoints. Never mutate session state via a public GET logout route. Keep CSRF tokens separate from JWTs. Use generic credential errors and honor 429 rate limits.

## Django API contract

Paths below are relative to DJANGO_API_BASE_URL. Preserve trailing slashes. Use application/json. Successful responses wrap results in data with success=true. Errors use success=false and error.code, error.message and optional error.details. Map nested profile field errors to their form controls.

- POST auth/token/ accepts {"username":"admin","password":"<password>"} or {"email":"sam@example.com","password":"<password>"}. Send exactly one identifier. The username field also accepts email, so a single input can use that field. Returns 200 with data.access and data.refresh.
- POST auth/token/refresh/ accepts {"refresh":"<server-only refresh token>"}. Read data.access and handle data.refresh when returned.
- GET auth/me/ returns id, username, email, full_name, first_name, last_name, date_joined, role and nullable profile inside data.
- Add an authenticated change-password form. Forward old_password, new_password and new_password_confirm via a CSRF-protected POST /api/session/change-password to auth/change-password/. On success clear both cookies and require a new login.
- POST auth/register/ returns 201. Send this exact shape with user-entered values. Do not request role or staff flags. Keep phone numbers as strings and academic_year as a positive integer. Send full_name intact without guessing how to split names.

```json
{
  "username": "student101",
  "email": "student101@example.com",
  "password": "<entered password>",
  "password_confirm": "<repeated password>",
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

## Acceptance tests

Test mobile and desktop navigation, registration and duplicate field errors, both login identifiers, wrong password, session persistence after reload, direct dashboard access without a session, expired access with valid refresh, invalid refresh, 403, 429, network failure, cross-origin request rejection and logout followed by browser Back. Verify cookie flags and ensure JWTs are absent from JavaScript-readable storage, page source and browser-facing JSON. Use isolated test accounts. Document how to run the frontend and Django together. Clearly distinguish mocked tests from live integration tests.

Security references: [MDN Set-Cookie](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie) and [OWASP CSRF prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html).
