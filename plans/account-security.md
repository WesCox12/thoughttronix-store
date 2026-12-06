# Plan: The ThoughtTronix Store — Account Security Center

> Source PRD: `prd/account-security-center.md`. The PRD owns the requirements; this plan owns the sequence. Where a phase says "per the PRD," the PRD's wording wins — do not improvise alternatives. Read `docs/testing.md` before writing tests. The suite is green and Ruff is clean at every phase boundary.

## Architectural decisions

Durable decisions that apply across all phases:

- **Owning app**: `accounts`. Cross-model workflows (email confirmation, email change, rate-limit checks, event recording) live in a service module in `accounts`; views stay thin; forms own their validation.
- **Models**:
  - `accounts.User` gains `email_verified` (bool, default false), `pending_email` (nullable), and `email_claim_cleared` (bool, default false); `email` becomes nullable with blanks stored as `NULL`. `email_claim_cleared` is a plan-level detail the PRD leaves open: it persists the "add a different address" notice (story 21) on the account itself, so the notice works in Phase 2 without `SecurityEvent` and never depends on it later. A conditional unique constraint on the lowercased `email` applies only where `email_verified` is true. Usernames reject `@`.
  - `SecurityEvent` — FK to `User` (nullable), event type, timestamp, IP, truncated user agent, typed identifier (failed sign-ins only). Indexed for rate-limit queries. Never stores a credential.
  - `UserSession` — FK to `User`, session key, IP, truncated user agent, sign-in time.
- **Migrations**: all new `User` fields arrive in one migration (Phase 1), with its data step. `SecurityEvent` (Phase 4) and `UserSession` (Phase 9) get their own.
- **URLs** (all in the `accounts` namespace):
  - `/accounts/security/` — `accounts:security`, login required, linked from the navbar beside Addresses.
  - Verification, resend, email change, password change, password reset, and sign-out-other-sessions URLs are named `accounts:*`. Django's built-in auth views keep their conventional template names (`registration/…`).
- **Authentication**: a custom backend. An identifier containing `@` matches only verified emails, case-insensitively; anything else matches only usernames. Inactive-user rejection and timing-attack mitigation are preserved.
- **Tokens**: verification tokens are built like Django's password-reset tokens, hashing `email`, `pending_email`, and `email_verified`, so they are single-use with no token table.
- **Settings** (read from `.env` via environs, working defaults): `EMAIL_VERIFICATION_TIMEOUT` (86400), `PASSWORD_RESET_TIMEOUT` (3600), and one setting per rate limit in the PRD's table. The console email backend stays.
- **Client IP**: `REMOTE_ADDR` only.
- **Activity logging starts in Phase 4.** Phases 1–3 record no security events. Phase 4 adds logging for everything built so far, and every later phase records its own events.
- **Password notifications go only to verified addresses.** Password-change and password-reset notifications are sent only when the account's `email` is verified. An unverified address may be a typo or someone else's claim, so it never receives security mail about the account; an account without a verified email changes its password with no notification.
- **Credential protection** is tested in every phase that handles a credential: no password, token, reset link, verification link, or session key ever appears in a `SecurityEvent`, a flash message, a log line, or a page other than the email that legitimately carries the link.
- **No dead UI.** A phase shows only controls that work in that phase. Reminders that point to a later feature are plain text until that feature lands.

---

## Phase 1: Email on the account, and the Security Center page

**User stories**: 1, 2, 3, 4, 12, 13, 37, 38, 39

### What to build

Make email part of the account and give customers a page that tells them its state. One migration adds the new `User` fields, makes `email` nullable, converts blanks to `NULL`, marks every existing email unverified, sets `email_claim_cleared` false everywhere, and stops — changing nothing — with a list of names if any username contains `@`. Duplicate unverified emails are allowed. Signup requires an email, rejects one already verified on another account, accepts one only claimed by unverified accounts, and rejects usernames containing `@`. The admin shows and edits `email_verified`, `pending_email`, and `email_claim_cleared`. The seed creates demo accounts with verified emails. `/accounts/security/` shows the email status section only: the address and whether it is verified, a text reminder to add an email when there is none, and a text reminder to verify when unverified. No buttons appear yet — resend arrives in Phase 2 and change-email in Phase 8.

### Acceptance criteria

- [ ] The migration converts blank emails to `NULL`, keeps `NULL` as `NULL`, marks every email unverified, leaves `email_claim_cleared` false on every account, writes no placeholder data, and allows duplicate unverified emails.
- [ ] With any username containing `@`, the migration fails without changing data and the error names every affected username.
- [ ] The database rejects two verified accounts with the same email in different capitalization; it accepts any number of unverified claims on one address.
- [ ] Signup without an email shows a field error; signup with an email verified elsewhere shows the PRD's "already verified" message; signup with an email only claimed by unverified accounts succeeds.
- [ ] Signup and the admin reject a username containing `@`.
- [ ] Staff can edit `email`, `email_verified`, and `pending_email` in the admin; marking an address verified that another account has verified shows a form error, not a server error.
- [ ] `accounts:security` requires login and shows email, verified status, and the correct reminder for each of the three states (none, unverified, verified). It contains no buttons or forms.
- [ ] The navbar links to the Security Center beside Addresses for signed-in users.
- [ ] After `seed`, every demo account has a verified email.
- [ ] Existing customers still sign in with their username and shop as before.
- [ ] *Manual:* `migrate` on the snapshot database, `seed`, sign up, view the Security Center in each email state.

---

## Phase 2: Email verification

**User stories**: 5, 14, 15, 16, 21, 22

### What to build

Customers prove they own their address. Signup sends a verification link. The Security Center's unverified state gains a working "resend link" button. Clicking a link confirms the address through a service-layer workflow in a single transaction: lock the affected rows, mark the address verified on the confirming account (moving `pending_email` into `email` when one is pending), and clear the same address from every other account's unverified `email` or `pending_email`. In the same transaction, every account that lost a claim gets `email_claim_cleared = True`; the Security Center reads that flag to show the notice asking them to add a different address. The notice is persisted on the `User` row, not in a session message or a `SecurityEvent` (which does not exist until Phase 4), so it appears whenever that customer next opens the Security Center, from any browser. The flag is cleared when that account confirms an address of its own (and, from Phase 8, when it submits a new one). Until Phase 8 the notice is plain text, per "no dead UI". The database constraint is the final guard: if a concurrent confirmation wins, the integrity error is caught and the customer sees the PRD's message. Expired, used, or invalid links render a friendly page with a "send a new link" action. Resends are not rate-limited yet (Phase 5).

### Acceptance criteria

- [ ] Signup sends exactly one verification email to the new address; the link confirms it.
- [ ] A confirmed link no longer works (single-use), and a link older than `EMAIL_VERIFICATION_TIMEOUT` is rejected; both show the friendly page with a working "send a new link" action.
- [ ] A tampered token or unknown user shows the same friendly page, never a 404 or 500.
- [ ] Confirming clears the address from every other account's unverified `email` and `pending_email` and sets `email_claim_cleared` on exactly those accounts; each sees the notice in the Security Center on a later request in a fresh session. Accounts that claimed nothing are untouched.
- [ ] An account whose flag is set clears it by confirming an address of its own; the notice then disappears.
- [ ] When the constraint rejects a confirmation (simulated race), the customer sees the "just confirmed by another account" message and no data changes — including no `email_claim_cleared` flags.
- [ ] The resend button sends a new link and appears only when the email is unverified.
- [ ] Credential protection: the token and link appear only in the email body — never in a flash message, the confirm page, or the Security Center.
- [ ] *Manual:* sign up, copy the link from the console, confirm; reuse it; create two accounts claiming one address and confirm from one.

---

## Phase 3: Sign in with a verified email

**User stories**: 6, 7, 8, 9

### What to build

The sign-in form accepts a username or a verified email. A custom authentication backend resolves the identifier per the architectural decision above, preserving Django's inactive-user rejection and its timing-attack mitigation. Wrong password, unknown identifier, and unverified email all produce one identical error.

### Acceptance criteria

- [ ] A customer signs in with their username, or with their verified email in any capitalization.
- [ ] An unverified email does not sign in; the account still signs in by username.
- [ ] Wrong password, unknown username, unknown email, and unverified email produce the identical error message.
- [ ] Inactive accounts cannot sign in by either identifier.
- [ ] The password hasher runs when no user matches (timing mitigation test).
- [ ] Credential protection: the submitted password is never re-rendered in the form after a failed attempt.
- [ ] *Manual:* sign in as a seeded customer by email, then by username.

---

## Phase 4: Security activity log

**User stories**: 35, 36

### What to build

Activity logging begins here. Add `SecurityEvent` and record every security action built so far: sign-in succeeded, sign-in failed (with the typed identifier and a nullable user for unknown identifiers), verification email sent, and email verified. The Security Center gains a "recent activity" section showing the customer's own 20 most recent events with time and IP. Events are retained. Later phases add their own event types as they ship.

### Acceptance criteria

- [ ] Successful and failed sign-ins, verification sends, and verifications each create one event with timestamp, IP from `REMOTE_ADDR`, and truncated user agent.
- [ ] A failed sign-in against an unknown identifier records the identifier with no user.
- [ ] `X-Forwarded-For` is ignored.
- [ ] The activity section shows only the signed-in customer's events, newest first, at most 20.
- [ ] Credential protection: after sign-ins with known passwords and verification flows with known tokens, no `SecurityEvent` field contains the password, the token, or the link.
- [ ] *Manual:* fail a sign-in, sign in, resend a verification link, and read the activity list.

---

## Phase 5: Rate limits on sign-in and verification resends

**User stories**: 10, 11, 17, 40

### What to build

Counts come from `SecurityEvent` rows in a time window — no cache. Failed sign-ins are limited per identifier + IP and per IP, with the PRD's defaults and its "try again in a few minutes" message. Verification resends are limited per account with the PRD's "please wait" message. Every block expires on its own, and no limit is keyed on the account alone, so an attacker on another network cannot lock out a customer. Each limit and window is a setting with a working default.

### Acceptance criteria

- [ ] After 5 failed sign-ins for one identifier from one IP within 15 minutes, the next attempt — even with the right password — shows the wait message.
- [ ] After 20 failed sign-ins from one IP across identifiers, the same.
- [ ] The same identifier from a different IP still signs in with the right password while the first IP is blocked.
- [ ] Blocks lift once the window passes (tested by moving event timestamps or time).
- [ ] A fourth resend within an hour shows the wait message and sends no email.
- [ ] Every limit is overridable in settings, and the app runs with no `.env`.
- [ ] Credential protection: blocked attempts record no password and the error never echoes it.
- [ ] *Manual:* trip the sign-in limit in the browser and read the message.

---

## Phase 6: Change password

**User stories**: 23, 24, 25

### What to build

The Security Center gains a password-change section built on Django's `PasswordChangeForm`, which requires the current password. On success the session auth hash is updated, so this browser stays signed in and every other session is signed out; the success message says so. A notification email with a "wasn't you?" pointer to password reset is sent only if the account's email is verified, and a "password changed" event is recorded either way.

### Acceptance criteria

- [ ] A wrong current password, mismatched new passwords, or a password that fails the validators each shows a field error and changes nothing.
- [ ] After a change, the changing client is still signed in and a second signed-in client is signed out.
- [ ] The success message says other sessions were signed out.
- [ ] An account with a verified email receives exactly one notification, at that address, pointing to password reset.
- [ ] An account with an unverified email, or with only a `pending_email`, sends no notification to any address; an account with no email sends none. Both change their password without error.
- [ ] A "password changed" event is recorded.
- [ ] Credential protection: neither the old nor the new password appears in the email, the event, or the response.
- [ ] *Manual:* sign in in two browsers, change the password in one, reload the other.

---

## Phase 7: Password reset

**User stories**: 26, 27, 28, 29, 30, 31, 32

### What to build

Forgotten-password recovery built on Django's reset views with DaisyUI templates and custom email text, linked from the sign-in page. Reset emails go only to verified addresses on active accounts with a usable password, and include the username. Unknown addresses and rate-limited requests (per address and per IP, per the PRD) show the same "check your inbox" page and send nothing. Links work once and expire after `PASSWORD_RESET_TIMEOUT`. Invalid, expired, or used links show a friendly page with a "request a new link" action. A successful reset does not sign the customer in: it redirects to sign-in with a message that the password was updated and other sessions were signed out, sends a notification email to the account's verified address (the same address the reset link went to), and records "reset requested" and "reset completed" events.

### Acceptance criteria

- [ ] A verified address receives one reset email containing the username and a link; the link resets the password.
- [ ] Unverified, unknown, inactive, and unusable-password addresses send nothing and render a page identical to the success case.
- [ ] The 4th request for one address in an hour, and the 11th from one IP, send nothing and render the identical page.
- [ ] A used link and a link older than `PASSWORD_RESET_TIMEOUT` show the friendly page with a working "request a new link" action.
- [ ] After reset, the customer lands on sign-in, is not signed in, sees the PRD's message, and a previously signed-in client is signed out.
- [ ] One notification email is sent after reset, to the account's verified address only; "reset requested" and "reset completed" events are recorded.
- [ ] Credential protection: the token, link, and new password never appear in an event, a flash message, or the "check your inbox" page.
- [ ] *Manual:* reset a seeded customer's password from the console link; reuse the link.

---

## Phase 8: Change email

**User stories**: 18, 19, 20

### What to build

The Security Center's email section gains a change-email form (and the "add an email" reminder becomes a working form) that requires the current password. The requested address goes into `pending_email` and receives a verification link; the current verified `email` keeps working for sign-in and reset until the new one is confirmed, using the Phase 2 confirmation workflow. The Phase 2 claim-cleared notice becomes a pointer to this form, and submitting a new address clears `email_claim_cleared`. The old address receives a notification with instructions to contact store staff — no reset pointer, per the PRD. The form rejects an address already verified on another account. An "email change requested" event is recorded.

### Acceptance criteria

- [ ] A wrong current password shows a field error and changes nothing.
- [ ] A new address verified elsewhere is rejected with the PRD's message.
- [ ] After a request, `email` is unchanged, `pending_email` holds the new address, and sign-in and reset still use the old verified address.
- [ ] Confirming the link moves `pending_email` into `email`, marks it verified, and clears competing claims.
- [ ] The old address receives a notification with staff-contact instructions and no reset link; an account with no prior email sends no such notice.
- [ ] A customer with no email can add one from the Security Center.
- [ ] A customer whose claim was cleared sees the notice with the working form; submitting a new address clears `email_claim_cleared` and removes the notice.
- [ ] An "email change requested" event is recorded.
- [ ] Credential protection: the password and verification token never appear in an event, a message, or the old-address notification.
- [ ] *Manual:* change a seeded customer's email, sign in by the old email, confirm, sign in by the new one.

---

## Phase 9: Active sessions and "sign out other sessions"

**User stories**: 33, 34

### What to build

Add `UserSession`: a row is created on sign-in and removed on sign-out. Django's `login()` rotates the session key, so the row is written after login with the post-rotation key.

Phase 9 also retrofits the Phase 6 and Phase 7 password flows, because the session auth hash alone leaves stale state behind:

- **Password change rotates the key.** `update_session_auth_hash` calls `cycle_key()`, so the changing browser's session key changes. The current session's `UserSession` row is updated to the new key in the same request; otherwise the list's cleanup would treat this browser's row as dead and delete it.
- **Invalidated sessions still exist in the store.** The auth-hash mismatch only signs a session out when that session is next used; until then its data stays in the session store, and the list would show it as live. So after a password change, the service deletes every *other* tracked session for the account from the session store along with its row, keeping the current one. After a password reset, it deletes *every* tracked session for the account, since the resetting client is not signed in.

These cleanups use the same service function as "sign out other sessions" and record no extra event — the "password changed" and "reset completed" events already cover them. Sessions without a tracking row (predating this phase) still end through the auth hash, as before.

The Security Center lists the customer's active sessions (IP, browser, sign-in time, "this session" marked), skipping and removing rows whose session no longer exists in the session store. A "sign out other sessions" action, confirmed with the current password, deletes every other tracked session from the store along with its row, keeps the current one, and leaves the password unchanged. An "other sessions signed out" event is recorded. Sessions that predate this phase are not listed and not affected.

### Acceptance criteria

- [ ] Signing in creates one row whose session key matches the client's post-login session key; signing out removes it.
- [ ] The list shows only the customer's live sessions; rows for expired or password-invalidated sessions are hidden and deleted.
- [ ] After a password change, the changing client's row carries its new (rotated) session key, it still appears in the list marked "this session", and it is not deleted by the list's cleanup.
- [ ] After a password change, every other tracked session for the account is gone from both the session store and `UserSession`; another user's sessions are untouched.
- [ ] After a password reset, every tracked session for the account is gone from both the session store and `UserSession`.
- [ ] Neither cleanup records an "other sessions signed out" event.
- [ ] A wrong password changes nothing.
- [ ] With the correct password, a second signed-in client is signed out, the current client stays signed in, and the password hash is unchanged.
- [ ] An "other sessions signed out" event is recorded.
- [ ] Credential protection: session keys never appear in the page, an event, or a message; the confirming password is never stored or echoed.
- [ ] *Manual:* sign in in two browsers, view the list, sign out the other.

---

## Phase 10: Finishing pass

**User stories**: none new

### What to build

No new features. Update `CLAUDE.md` (Security Center, service module, new models, settings), the README if setup changes, and `prd/core-platform.md` wherever it says signup collects no email. Append a `PROMPTS.md` entry. Walk the whole feature by hand on a freshly seeded database.

### Acceptance criteria

- [ ] Docs describe the new models, URLs, settings, and where the security workflows live.
- [ ] `seed` runs twice without error; full suite green; Ruff clean.
- [ ] *Manual:* every story from 1 to 40 is exercised once in the browser.
