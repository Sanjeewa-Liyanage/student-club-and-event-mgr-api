# Enable Continue with Google in ClubSync

ClubSync uses Google Identity Services in popup mode. Only the public Web OAuth
client ID is needed. Keep the Gmail app password separate. No Google client
secret, API key, service account or Gmail API access is required here.

1. Select or create a project in [Google Cloud Console](https://console.cloud.google.com/).
2. Open [Google Auth Platform → Branding](https://console.cloud.google.com/auth/branding).
   If prompted, click **Get started**. Enter ClubSync, your user support email
   and developer contact email. Select **External** for personal Gmail users.
   Complete the consent setup and save.
3. In [Audience](https://console.cloud.google.com/auth/audience), add the Google
   accounts you will test with under **Test users** if the project is in testing.
4. In [Clients](https://console.cloud.google.com/auth/clients), click **Create client**.
   Choose **Web application**, name it ClubSync Local, and add both origins
   below under **Authorized JavaScript origins**. Leave redirect URIs empty.

   - `http://localhost`
   - `http://localhost:3000`

5. Click **Create**. Copy the client ID ending in `.apps.googleusercontent.com`
   into the existing backend `.env` entry. Replace the example below.

   ```dotenv
   GOOGLE_CLIENT_ID=123456789-example.apps.googleusercontent.com
   ```

6. Restart Django so it reads the updated environment. On a fresh checkout
   install the updated Python requirements and run `python manage.py migrate`
   first. The frontend reads the public ID at runtime. No frontend key is needed.
7. Open [registration](http://localhost:3000/register) and select **Continue with Google**.
   Use a Gmail or Google Workspace account whose email is unused in ClubSync.
   Complete the profile, sign out, then try [login](http://localhost:3000/login)
   with the same identity. The second visit should skip profile creation.

If the button is missing, check [the local session configuration](http://localhost:3000/api/session/google)
for a nonempty client ID and confirm the Django server is running. For an origin error,
match the scheme, hostname and port exactly. Use localhost consistently. For deployment,
configure the actual HTTPS frontend origin and review the production audience and branding.
Existing password accounts retain their original login method; matching emails do not link accounts.

Google references include [Web client setup](https://developers.google.com/identity/gsi/web/guides/get-google-api-clientid),
[consent and audience setup](https://developers.google.com/workspace/guides/configure-oauth-consent)
and [server-side ID token verification](https://developers.google.com/identity/gsi/web/guides/verify-google-id-token).
