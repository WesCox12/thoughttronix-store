# PRD: The ThoughtTronix Store — Account Security Center

*"Your Thoughts, Our Business." Ideally nobody else's.*

---

## Problem Statement

Customer accounts at ThoughtTronix are protected by a username and a password, and by nothing else. Signup deliberately asks for the minimum — a username and a password — so most customers have no email address on file, and the ones that do have never proven they own it. Nothing stops two accounts from sharing an address.

That leaves customers with no way to help themselves when something goes wrong:

- A customer who forgets their password has no recovery path at all. There is no password reset, and there would be nowhere to send one.
- A customer who forgets their username cannot sign in, because the username is the only thing the sign-in form accepts.
- A customer who wants to change their password cannot — there is no page for it.
- A customer whose password has leaked has no way to find out someone else is using their account, and no way to throw an intruder out.
- Nothing slows down someone guessing passwords, or someone using a store form to flood a stranger's inbox.

We need customers to have a verified email address that identifies and recovers their account, to be able to change and reset their password safely, and to be able to see and control what is happening to their account — without locking anyone out of shopping, and without losing or inventing any existing customer's data.

## Solution

A signed-in customer gets an **Account Security Center**: one page that shows the state of their email address, lets them change their password, lists and signs out their other sessions, and shows their recent security activity.

Email becomes part of the account. Signup asks for one. Customers confirm ownership by clicking a one-time link; a verified email can then be used to sign in (in place of the username) and to receive password-reset links. Only verified addresses are reserved: the first account to confirm an address owns it, so typing someone else's email at signup can never block them from their own address.

Forgotten passwords are reset through Django's own reset flow, by a link that expires after an hour and works once. Changing a password requires the current one and signs out every other device. Customers are emailed whenever their password or email changes, so a takeover does not go unnoticed. Failed sign-ins and security emails are rate-limited by who is asking and from where, so attackers are slowed without ever being able to lock a real customer out.

Existing accounts migrate without data loss: their emails are kept but marked unverified, missing emails stay missing, and the customer is reminded — never forced — to fix it. They keep signing in with their username and shopping as before.

## User Stories

**Visitor (signing up)**

1. As a visitor, I must enter an email address when I create an account, so that my account has a way to be recovered.
2. As a visitor, I am told if the email I enter is already verified on another account, so that I know to sign in or reset instead.
3. As a visitor, I can sign up with an email someone else has claimed but never verified, so that an unconfirmed typo or a squatter cannot keep me out of my own address.
4. As a visitor, I cannot choose a username containing `@`, so that a username can never be confused with an email address at sign-in.
5. As a new customer, I am sent a verification link after signup, so that I can prove the address is mine.

**Customer — signing in**

6. As a customer, I can sign in with either my username or my verified email address, so that I am not stuck if I forget one of them.
7. As a customer, my email matches regardless of capitalization, so that `Jane@Example.com` and `jane@example.com` both work.
8. As a customer whose email is not yet verified, I can still sign in with my username and shop normally, so that verification never blocks a purchase.
9. As a customer, a mistyped password and an unknown account produce the same error, so that the sign-in form cannot be used to discover who has an account.
10. As a customer, after too many failed attempts I am told to wait a few minutes and the block lifts on its own, so that I am slowed but never permanently locked out.
11. As a customer, someone guessing my password from another network cannot lock me out of my account.

**Customer — email verification and changes**

12. As a customer, I can see in the Security Center whether my email is verified, so that I know whether reset and email sign-in will work for me.
13. As a customer without an email on file, I see a reminder in the Security Center to add one, so that I can make my account recoverable.
14. As a customer with an unverified email, I see a reminder to verify it, with a button to resend the link.
15. As a customer, I can click a verification link to confirm my address, so that it becomes usable for sign-in and reset.
16. As a customer, if my verification link has expired, been used, or is invalid, I see a plain explanation and a button to send a new one.
17. As a customer, I cannot request unlimited verification emails, and I am told to wait when I hit the limit.
18. As a customer, I can change my email address after re-entering my current password, so that someone at my unlocked computer cannot redirect my account recovery.
19. As a customer changing my email, my current verified address keeps working until the new one is confirmed, so that a typo never leaves me without a recovery address.
20. As a customer, I am emailed at my old address when my email is changed, with instructions for contacting store staff if I did not make the change.
21. As a customer whose unverified email was confirmed by another account first, I see a notice in the Security Center asking me to add a different address.
22. As a customer, if someone else confirms the same address at the same moment I do, I see a clear message rather than a server error.

**Customer — passwords**

23. As a customer, I can change my password from the Security Center by entering my current password and a new one.
24. As a customer, after changing my password I stay signed in on this browser while every other session is signed out, and the success message tells me so.
25. As a customer, I am emailed when my password changes, so that I notice if it wasn't me.
26. As a customer who forgot my password, I can request a reset link sent to my verified email address.
27. As a customer, the reset email tells me my username, so that it also rescues me if I forgot that.
28. As a customer, the reset request page looks the same whether or not my address has an account, so that nobody can use it to probe for customers.
29. As a customer, my reset link works once and expires after an hour, so that an old email in my inbox cannot be used to take over my account.
30. As a customer, if my reset link has expired, been used, or is invalid, I see a plain explanation and a button to request a new one.
31. As a customer, after resetting my password I am sent to the sign-in page and must sign in with the new password; the message tells me other sessions were signed out.
32. As a customer, nobody can flood my inbox with reset emails by submitting my address repeatedly.

**Customer — sessions and activity**

33. As a customer, I can see my active sessions in the Security Center.
34. As a customer, I can sign out all my other sessions after confirming my current password, without having to change my password.
35. As a customer, I can see my recent security activity — sign-ins, failed sign-ins, password changes, email changes — with when and from what IP address, so that I can spot something I didn't do.
36. As a customer, I am confident my activity log never contains my password, reset links, or any other credential.

**Employee (staff)**

37. As an employee, I can fix a customer's email or mark it verified in the Django admin, so that I can help a customer who cannot recover their account on their own.
38. As an employee running the migration, if any existing username contains `@`, the migration stops and names the affected accounts, so that I can correct them by hand — using the previous application version or a migration-compatible database maintenance procedure — before retrying.

**Developer**

39. As a developer, the seed command produces demo accounts with verified emails, so that reset and email sign-in can be exercised immediately.
40. As a developer, every timeout and rate limit has a working default and can be changed in `.env`, so that the app runs with no `.env` present.

## Implementation Decisions

**Data model (`accounts.User`)**

- `email` becomes nullable at the database level. Blank values are stored as `NULL` so that empty addresses never collide. Forms require an email for new signups.
- New field `email_verified` (boolean, default false).
- New field `pending_email` (nullable) holds a requested new address during an email change; `email` keeps the current address until the new one is verified.
- **Uniqueness applies only to verified emails.** A conditional unique constraint on the lowercased email, applied only where `email_verified` is true. Any number of unverified accounts may claim the same address. *(This revises the original "every email unique" requirement; approved explicitly.)*
- Usernames gain a validator rejecting `@`, applied to new and changed usernames.

**Migration**

- Blank emails are converted to `NULL`; `NULL` emails stay `NULL`. No placeholder or invented data is written.
- Every existing email is marked unverified — no prior ownership confirmation exists in the system.
- Because only verified emails must be unique, duplicate unverified emails among existing accounts do **not** stop the migration; they become competing unverified claims.
- If any existing username contains `@`, the migration stops without changing data and lists the affected usernames. They must be corrected before retrying, using either the previous application version (whose admin still matches the unmigrated database) or a migration-compatible database maintenance procedure — one that works against the unmigrated schema, such as a direct update of the username column. The Django admin of the new version cannot be used: its `User` model expects columns the unmigrated database does not have yet, so its user pages fail until the migration has run.
- Consequence, accepted: an existing customer who has forgotten their password cannot reset it until they have verified an email, and needs staff help in the meantime.

**Seed command**

- Demo accounts are created with verified emails.

**Authentication**

- A custom authentication backend resolves the sign-in identifier: if it contains `@`, it matches only verified emails, case-insensitively; otherwise it matches only usernames. Because usernames cannot contain `@`, the two lookups can never overlap and an identifier can never authenticate against the wrong account.
- The backend preserves Django's inactive-user rejection and its timing-attack mitigation (running the password hasher when no user matches).
- Wrong password and unknown identifier produce one identical error message.
- Accounts without a verified email sign in with their username, unchanged.

**Email verification**

- Verification links use a token generator built the same way as Django's password-reset tokens. The token's hash covers the email, the pending email, and the verified flag, so confirming makes the token invalid — links are single-use without a token table.
- Links expire after `EMAIL_VERIFICATION_TIMEOUT` seconds (default 86400, read from `.env`).
- Expired, used, or invalid links render a friendly page with a "send a new link" action.
- Confirmation is a service-layer workflow run in a single transaction: lock the affected rows, mark the address verified on the confirming account (moving `pending_email` into `email` for a change), and clear the same address from every other account's unverified `email` or `pending_email`. Those accounts get a Security Center notice.
- The database constraint is the final guard. If a concurrent confirmation wins the race, the integrity error is caught and the customer sees a message that the address was just confirmed by another account — never a server error.
- Signup and email-change forms reject an address already verified on another account.
- Changing an email requires the current password, sends a verification link to the new address, and notifies the old address.

**Password reset**

- Built on Django's built-in reset views, with custom DaisyUI templates and custom email text.
- Reset emails go only to verified addresses on active accounts with a usable password. The email includes the account's username.
- Unknown addresses (and rate-limited requests) show the same "check your inbox" page.
- `PASSWORD_RESET_TIMEOUT` is read from `.env`, default 3600 seconds.
- Invalid, expired, or used links show a friendly page with a "request a new link" action.
- After a successful reset, the customer is not signed in automatically; they are redirected to sign-in with a message that their password was updated and other sessions were signed out.

**Password change**

- Built on Django's `PasswordChangeForm`, which requires the current password.
- After success, the current session's auth hash is updated, so this browser stays signed in and every other session is invalidated. The success message says so.
- A notification email is sent.

**Security notification emails**

- Sent on password change, password reset, and email change.
- Password change and password reset notifications include a "wasn't you?" pointer to password reset.
- Email change notifications go to the **old** address and include instructions for contacting store staff if the change was unauthorized. They do not point to password reset, because a reset link would go to the account's verified address, which may already be under an attacker's control.
- The console email backend stays; real delivery is out of scope.

**Sign out other sessions**

- Django's session auth hash is derived from the password hash, so it can only invalidate sessions when the password changes. It is therefore **not** the mechanism for this action. It remains the mechanism for signing out other sessions after a password change or reset.
- Sessions are instead tracked explicitly. A new model, `UserSession`, records each signed-in session: user, session key, IP address, truncated user agent, and sign-in time. A row is created on sign-in and removed on sign-out.
- "Sign out other sessions" is a Security Center action, confirmed with the current password. It deletes every other tracked session for the customer from the session store, along with its tracking row, and keeps the current session. The password is unchanged.
- The active-session list in the Security Center reads from `UserSession`. Rows whose session no longer exists in the session store (expired, or invalidated by a password change) are not shown and are removed.
- Sessions that began before this feature ships have no tracking row. They are not listed and are not affected by this action; they end at sign-out, expiry, or the next password change.

**Security activity log**

- New model `SecurityEvent`: user (nullable, for failed sign-ins against unknown identifiers), event type, timestamp, IP address, truncated user agent, and the typed identifier for failed sign-ins.
- Event types include: sign-in succeeded, sign-in failed, password changed, password reset requested, password reset completed, email change requested, email verified, verification email sent, other sessions signed out.
- **Never** stores passwords, tokens, reset or verification links, or any other credential.
- The Security Center shows each customer only their own most recent 20 events. Rows are retained.
- Indexed for the rate-limit queries below.

**Rate limiting**

- Counts are derived from `SecurityEvent` rows within a time window — no cache or new infrastructure, consistent across processes and restarts.
- Limits are keyed on the attacker's position (identifier + IP, or IP), never on the account alone, so no one can lock a real customer out indefinitely. Every block expires on its own.
- Defaults, each configurable in `.env`:

| Action | Limit | Response when exceeded |
|---|---|---|
| Failed sign-ins, one identifier from one IP | 5 per 15 min | "Too many attempts — try again in a few minutes" |
| Failed sign-ins, one IP, any identifiers | 20 per 15 min | Same |
| Reset emails per address | 3 per hour | Normal "check your inbox" page; no email sent |
| Reset emails per IP | 10 per hour | Normal "check your inbox" page; no email sent |
| Verification resends per account | 3 per hour | "Please wait before requesting another link" |

- Client IP comes from `REMOTE_ADDR` only. `X-Forwarded-For` is not trusted.

**Security Center page and URLs**

- Lives in the `accounts` app at `/accounts/security/`, named `accounts:security`, login required. Linked from the navbar beside Addresses.
- Sections: email status (verify, resend, change; reminders and notices), password change, active sessions with "sign out other sessions", recent activity.
- Reset, verification, and email-change URLs are named within the `accounts` namespace.
- Templates follow the project template rules (Tailwind, DaisyUI, HTMX); Django's built-in auth views use their conventional template names.

**Architecture**

- Cross-model workflows — email confirmation, email change, rate-limit checks, event recording — live in a service module in the `accounts` app. Views stay thin; forms own their validation.
- Staff support for account recovery is the existing Django admin, extended to show and edit `email_verified` and `pending_email`. No new back-office screen.

## Out of Scope

- **Two-factor authentication.** A separate feature with its own PRD and implementation plan.
- **Customer-initiated account deletion.** A separate feature with its own PRD and plan; it interacts with order history and dashboard data retention.
- Real email delivery (SMTP or a provider). The console backend remains.
- Pruning or archiving old `SecurityEvent` rows.
- Trusting proxy headers for client IP; to be revisited if the store is deployed behind a reverse proxy.
- A dedicated back-office screen for account recovery.
- Expiring unverified email claims on a schedule (the project has no scheduled jobs).

## Further Notes

- **Revised uniqueness requirement.** The interview first settled on "every email unique." Adding verification introduced a squatting problem: an unverified claim could block the real owner, who could not reset the squatter's account either. The requirement was explicitly revised so that only verified emails are unique and the first verified claim wins.
- **Migration behavior, recorded together:** blank → `NULL`; every existing email unverified; duplicate unverified emails allowed; usernames containing `@` stop the migration with a list of affected accounts, to be corrected with the previous application version or a migration-compatible maintenance procedure before retrying; no customer data is deleted, overwritten with placeholders, or invented.
- **Enumeration resistance is a cross-cutting rule:** sign-in errors, the reset request page, and rate-limited reset requests never reveal whether an account or address exists. Verification resend messages may be specific because the customer is signed in.
- **Exception — email availability at signup.** The signup form tells a visitor when an address is already verified on another account (story 2). This deliberately reveals that a verified account exists for that address. It is accepted because the alternative — silently accepting the address — would leave the visitor with an account they cannot verify and no explanation. Only verified addresses are revealed; unverified claims never block signup and are never disclosed. The same disclosure occurs on the email-change form, which is only reachable by a signed-in customer who has re-entered their password.
- **Known residual risk:** password guessing spread across many IP addresses is not fully stopped by per-IP limits. Password validators and change notifications are the mitigation; two-factor authentication is the real fix and is deferred.
