# Integrate email password recovery in ClubSync

Work in the Next.js `clubsync-web` repository. Implement and test the complete forgot-password and reset-password experience. Follow `AGENTS.md` and read the installed Next.js route handler guide. Keep Django, Gmail configuration, registration, authenticated password changes and existing login redirects unchanged. Gmail sends the code from the backend. No Gmail credentials or new public environment variables belong in the frontend.

## User journey

1. In `src/app/form.tsx`, add a **Forgot password?** link beside the password field on sign-in only. Link to a public `/forgot-password` page. Reuse the ClubSync brand, auth layout, buttons, typography and password visibility controls. Include **Back to sign in** throughout.
2. Ask for the account email. Trim it and validate it before sending. On success, show “If this email is linked to an eligible account, check your inbox for a six-digit code.” Include a spam-folder reminder. Never disclose whether an account exists.
3. Show only the verification form as step two on the same page. Keep the email in component state and offer **Change email**. Clear the code and passwords when switching addresses. Use a single labeled text input with numeric keyboard, one-time-code autocomplete, paste support and exactly six ASCII digits. Preserve leading zeros. Submit email and OTP to verify-otp. Only after HTTP 200 with a valid reset_token, unmount the code field and show step three. Ask for **New password** and **Confirm new password** with new-password autocomplete, a 128-character limit and a match check. Preserve password whitespace. Keep the single-use reset token in component memory for up to five minutes. Clear it when changing email, restarting or completing recovery. Never persist or log it. Reset requires this token and the same email.
4. Explain that codes expire in 10 minutes and five wrong guesses invalidate a code. Enable **Resend code** after 60 seconds, using the same request endpoint. On a successful resend request, clear the code and restart the cooldown. Explain the limit of five sends per account per hour. Treat timers as guidance since the backend may silently suppress delivery. Allow users returning after a reload to enter their email and an existing code without requesting another.
5. On successful reset, clear sensitive form state and navigate with `location.replace("/login?changed=1")`. Check the existing banner in `src/app/form.tsx` and ensure it tells users to sign in with their new password. Do not sign them in automatically.

## Connect the existing session routes

Use `post(action, body)` from `src/app/session-action.tsx`. Extend the POST handler in `src/app/api/session/[action]/route.ts` after its origin, CSRF and JSON checks and before its login/register allowlist. Validate each payload with Zod and forward only the specified fields. All three actions are public and require no JWT. Extend the typed path union in `src/lib/session.ts` and use the existing server-only `django()` helper.

| Browser POST | Django POST | JSON body |
|---|---|---|
| `/api/session/forgot-password` | `/api/v1/auth/forgot-password/` | `{"email":"student@example.com"}` |
| `/api/session/verify-otp` | `/api/v1/auth/verify-otp/` | `{"email":"student@example.com","otp":"012345"}` |
| `/api/session/reset-password` | `/api/v1/auth/reset-password/` | `{"email":"student@example.com","reset_token":"<verified token>","new_password":"Example-Only-28!x","new_password_confirm":"Example-Only-28!x"}` |

**Handle null success data.** Only forgot-password and reset-password return HTTP 200 with `{"success":true,"data":null,"message":"..."}`. Verification returns data.reset_token, a 43-character URL-safe string. Validate it server-side, then return only reset_token through the no-store session route. Reject missing or malformed tokens. Return a safe message through `reply()` in `src/lib/access.ts`. After reset success, call `clear()` to remove stale local access and refresh cookies. Do not clear sessions on a code request or failed reset.

## Errors and accessibility

- Map Django's `error.details` to inline errors for email, OTP and both password fields. Show “Invalid or expired code” for the corresponding 400 response even when no field details exist. Keep the user on the code form after failed verification. Keep password validation errors on step three. Return to the email step for an expired or rejected reset token.
- Handle 403 with a retry or reload prompt. Preserve 429 and Retry-After, disabling the affected action for the indicated interval. Show a temporary availability message for 502, 503 and network failures. Never display raw exceptions or return empty error objects.
- Disable duplicate submissions and conflicting resend actions while pending. Restore controls after failures. Associate labels and errors with inputs, announce status changes, focus the first error and support keyboard navigation and mobile widths.
- Keep responses private and uncached. Never put email, passwords or codes in URLs, logs, analytics, persistent browser storage or cookies.

## Verification and delivery

Extend the Playwright mock Django server and tests in `tests/session.spec.ts`. Use realistic null-data responses. Assert that password fields are absent until verification succeeds. Cover desktop and mobile success, existing-code entry, leading-zero paste, exact forwarded fields, mismatched passwords, weak passwords, invalid or expired codes, resend cooldown, 429, unavailable email, missing CSRF, cross-origin rejection, stale cookie removal and return to login. Confirm existing login and registration still work.

Run lint, TypeScript checks, Playwright and a production build. Report files changed, checks passed or blocked, and any remaining issues. Distinguish mocked tests from live Gmail delivery. Use mocked mail for automated tests. Do not send real emails or change real account passwords without explicit authorization.
