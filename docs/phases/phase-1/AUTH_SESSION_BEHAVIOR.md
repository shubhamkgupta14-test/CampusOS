# Development prefill and logout

## Development prefill

Root login, School login, invitation password confirmation and new staff-account creation use the same `developmentPassword` rule:

- Frontend `VITE_APP_ENV=development` and `VITE_DEV_AUTO_PREFILL_PASSWORD=true`.
- Backend public config confirms `app_env=development`, enabled password prefill and a configured development password.
- Backend `DEV_FIXED_PASSWORD_ENABLED` and `DEV_AUTO_PREFILL_PASSWORD` must both be enabled. Test/production force these flags off and never return the password through public config.
- If either side is test/production, all credential fields start empty. Root email uses the same confirmed development condition as its password.
- Editing an existing staff account always leaves the optional temporary-password reset blank, including in development. Saving account details must not silently reset a password.
- School login's Root link is initially hidden and requires development confirmation and the explicit frontend/backend link flags. Root login's School login link remains available in all environments.

The preset is read from public runtime config, never copied into a source-code constant or bundle. Existing typed values are preserved when config arrives.

## Logout lifecycle

- Clear the local authenticated user immediately, unmounting private pages and resetting school branding while `POST /auth/logout` clears the HTTP-only cookie.
- Abort pending private requests and mark their generation obsolete. Late responses cannot update a new session or produce stale authentication toasts.
- Do not send new school, user-management, Root console or profile requests while the local session is closed.
- Account loading/login uses a version check so an obsolete `/auth/me` response cannot sign the user back in after logout.
- Deduplicate repeated logout clicks. A new login request waits for the pending logout to finish before sending credentials, so the old cookie-clear response cannot remove a newly established cookie.
- Public login, invitation and public-config endpoints remain available. Genuine public sign-in/logout failures retain normal error feedback; cancellation is silent.
- Background page loads consume cancelled request rejections. They do not start unauthorized retries after logout.

Backend cookie settings, MFA enforcement, Redis rate limits, role checks and token validation retain their existing behavior. This change does not add server-side token revocation.

## Verification

Frontend tests cover development/test/production combinations, new account creation versus optional password reset, invitation confirmation, Root link visibility, late private responses, immediate logout, duplicate clicks, stale initial account loading and logout/login cookie ordering.

Backend tests assert that test/production public config never exposes the development password even when unsafe flags are supplied.
