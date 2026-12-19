# ClubSync — Google sign-in and student registration

Work in the Next.js `clubsync-web` repository. Read `AGENTS.md` and the installed Next.js guides for scripts and route handlers. Inspect the existing GoogleButton and signInWithGoogle in `src/app/form.tsx`, the session route, and the Playwright tests. Finish and verify the existing integration. Keep one Google flow shared by login and registration. Leave Django and its credentials unchanged.

## Button design

- Show **Continue with Google** on both `/login` and `/register`. The button must display the **official multicolor Google “G” icon** beside the text. Use the Google Identity Services button rendered by `google.accounts.id.renderButton` with type `standard`, theme `outline`, size `large`, shape `pill` and text `continue_with`. Let Google render the logo once. Avoid a second icon, monochrome replacements, custom overlays or a separate decorative button.
- Center the button below the page heading and above the existing form. Use a subtle divider reading “or sign in with email” or “or register with email”. Hide the divider whenever the button is absent. Keep the current ClubSync styling, comfortable spacing, keyboard access and mobile layout. Prevent clipping or horizontal scrolling at 320 px.
- Read the public client ID from GET `/api/session/google` as `{client_id}`. If blank, leave the normal forms available without loading Google's script. When configured, load `https://accounts.google.com/gsi/client` once with next/script. Render a single working button after navigation, cancellation or remount. If the script fails, show a short fallback message and keep password login usable.

## Sign-in and registration

1. Open Google's account chooser from the official button. Use the popup callback's credential as the Google ID token. Cancellation should leave the current form usable.
2. Use the existing CSRF-aware `post("google", {credential})` helper from `src/app/session-action.tsx`. Send the credential to the same-origin Next.js route. Django verifies it. Never use browser-decoded claims to determine identity, role or access.
3. On **200**, continue to the existing validated destination or `/dashboard`. Returning users skip registration. Handle **202** separately before any generic success redirect.
4. On **202**, the Next.js route returns `{email, full_name}`. Show **Complete your student profile** with the verified email as read-only text. Prefill the editable full name. Reuse the six required profile fields below. Hide the Google button, email/password form and username input during this step. Provide **Finish registration** and **Cancel**. Keep the credential only in memory and discard it on cancel, success or expiry.
5. Submit the same credential plus the nested profile to POST `/api/session/google`. Preserve phone and registration numbers as strings. Send academic year as a positive integer. The backend creates the student and generates the username.

```json
{
  "credential": "<Google ID token>",
  "profile": {
    "full_name": "Sam Silva",
    "registration_number": "ST001",
    "faculty": "Computing",
    "degree_programme": "Software Engineering",
    "academic_year": 2,
    "phone_number": "0701234567"
  }
}
```

## Session and errors

Preserve the origin, CSRF, validation and no-store checks in `src/app/api/session/[action]/route.ts`. The existing Django helper targets `/api/v1/auth/google/`. On 200, save the Django access and refresh tokens in HTTP-only cookies and return only a success flag. On 202, validate the Django data and return only the two profile hints. Never expose app JWTs to browser code or store credentials in logs, URLs or persistent browser storage. No frontend OAuth secret or Gmail password is needed.

Show inline profile errors for 400. For 401 allow a fresh Google attempt. For 409 explain the account or registration-number conflict and offer the original sign-in method. Never auto-link accounts by email. Handle 403, 429, network errors and unavailable services with clear retry guidance. Prevent duplicate submissions. Preserve password registration, password recovery, logout and session refresh. Respect `has_password` from the current-user response when displaying password settings.

## Verification

Extend `tests/session.spec.ts` for first-time and returning users on both pages, missing configuration, script failure, cancellation, duplicate email, invalid credentials and profile correction. Assert the standard Google button options in the mock. Check that only one button is rendered and no JWT reaches the client response. Run lint, TypeScript, Playwright and the production build.

When a client ID is configured, visually inspect the real Google-rendered button on desktop and mobile for the multicolor G, readable text and spacing. A mocked button cannot verify the actual logo. Report changed files, checks and any live Google steps still unverified. Do not create a real account without authorization.
