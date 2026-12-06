# PROMPTS.md — AI Usage Log

This file is the record of AI use on this codebase. At the end of every
agent session, direct the agent to write the session log with this prompt:

> Append a session log to PROMPTS.md at the repo root, under today's date,
> newest entry at the top. Record every prompt I gave you this session, in
> order, including any corrections. End the entry with a short summary:
> the outcome, any places where I deviated from a recommended answer or
> asked follow-up questions, and anything that went sideways.

Two rules:

- Entries are added only by that prompt, never unprompted.
- New entries go at the top. Never rewrite or delete an old entry — the
  log is part of your work, and an honest log of a session that went
  sideways is worth more than a tidy one.

Each entry has this shape:

    ## YYYY-MM-DD — <one-line summary>

    ### Prompts
    1. ...

    ### Summary
    - **Outcome:** what was built and what was kept
    - **Deviations:** recommendations overridden, follow-up questions asked
    - **Sideways:** failures, wrong turns, and how they were caught

## 2026-12-05 — Account Security Center Phase 1: email on the account and the Security Center page

### Prompts
1. @prd/account-security.md @plans/account-security.md Do Phase 1.
2. I accept the additional database constraint and admin filter. Update prd/account-security.md to clarify that usernames containing @ must be corrected using the previous application version or a migration-compatible database maintenance procedure before retrying the migration. Keep the existing Git branch. How can I manually verify this phase in the browser? Provide the exact commands and walkthrough for each Phase 1 acceptance criterion, including any effects of running the seed command on existing data. Do not commit anything or proceed to Phase 2.
3. I completed the manual browser verification for Phase 1. All checks passed, including existing customer login, Security Center access protection, required email validation, rejection of usernames containing @, duplicate unverified email registration, verified email display, case-insensitive verified email uniqueness in both admin and signup, legacy accounts without email addresses, and successful checkout without an email address. We relied on the passing automated seed tests rather than running the destructive seed command. No implementation fixes were necessary. Review git status and recommend how to remove our manual test data and handle the tracked db.sqlite3 without losing preexisting data or committing test accounts and orders. Do not modify anything or commit yet.
4. Proceed with restoring db.sqlite3 from the committed snapshot and re-running the migration. Verify that the resulting database contains only the expected migration changes and that all preexisting data is preserved. Investigate whether the development server is using a different database, since the observed browser behavior does not match your database comparison. Do not commit anything yet.
5. I repeated checkout as the existing customer and successfully received an order number and order confirmation page. Verify that the new order exists in db.sqlite3 and that the cart was emptied. Then restore the committed database snapshot, re-run the migration, and confirm that all preexisting data is preserved and no manual test data remains. We will include the clean migrated database in the Phase 1 commit. Do not commit yet.
6. Append a session log to PROMPTS.md at the repo root, under today's date, newest entry at the top. Record every prompt I gave you this session, in order, including any corrections. End the entry with a short summary of the outcome, any deviations, follow-up questions, and anything that went sideways. Include the successful manual browser verification, order 157 confirmation, and database cleanup. Redact any test passwords from the log. Then run git add -A, git commit -m "Complete Account Security Center Phase 1", and git push. Confirm the working tree is clean and the push succeeded.

### Summary
- **Outcome:** Phase 1 of `plans/account-security.md` is built and
  committed on `feature/product-images`.
  - **Model:** `accounts.User` gains `email_verified`, `pending_email`
    and `email_claim_cleared`. `email` can be empty, and blanks are saved
    as `NULL`.
    - A conditional unique constraint on the lowercased email applies
      only to verified addresses.
    - A `UsernameValidator` (`accounts/validators.py`) rejects `@`.
    - `User.objects.with_verified_email()` finds the account that has
      verified an address.
  - **Migration `0003_email_verification_fields`:** it stops first,
    changing nothing, and names every username containing `@`. Otherwise
    it adds the fields, turns blank emails into `NULL`, leaves every
    email unverified and allows duplicate unverified emails.
  - **Signup:** requires an email and refuses one already verified on
    another account. An address claimed only by unverified accounts is
    accepted.
  - **Admin:** an "Email verification" fieldset, and a clash with
    another account's verified address shows as a form error.
  - **Security Center:** `/accounts/security/` (`accounts:security`)
    shows email status only: three states, text reminders, and no
    buttons or forms. It is linked in the navbar beside Addresses.
  - **Seed:** creates every account with a verified email.
  - **Tests:** new tests are in `accounts/test_security.py`, including
    two that run the migration itself, plus a seed test. The suite has
    286 tests, all passing, and Ruff is clean.
  - **Manual browser verification:** the user walked through every
    Phase 1 acceptance criterion and all passed. They relied on the
    passing automated seed tests instead of running the destructive
    `seed` command.
  - **Order 157:** a repeated checkout as `customer` produced order 157
    (PLACED, total 616, 3 lines matching the old cart), and Claude
    confirmed the cart was emptied.
  - **Database cleanup:** each round of manual testing was copied to
    the scratchpad first. `db.sqlite3` was then restored with
    `git restore` (byte-identical to the committed snapshot) and
    re-migrated.
    - A table-by-table comparison found only the 3 new columns, the
      `0003` row in `django_migrations` and that table's counter.
    - All 12 accounts are unchanged in every original field.
    - Every other table has the same row count.
    - Order 157, the test account `tester`, the admin log entry and
      the test sessions are gone. SQLite's integrity check passes.
    - The clean migrated database is committed with the code. Test
      passwords are redacted from this entry.
- **Deviations:**
  - Claude added two things the plan didn't ask for, and the user
    accepted both:
    - a `verified_email_present` check constraint (no verified flag
      without an email);
    - an "email verified" admin list filter.
  - **PRD conflict:** the PRD said staff fix `@` usernames in the
    Django admin. Claude pointed out that the new version's admin can't
    load user pages before the migration has run. The user had the PRD
    revised to say the previous application version or a
    migration-compatible database maintenance procedure.
  - **Committing:** the user kept the existing branch, chose to commit
    the clean migrated database rather than leave `db.sqlite3` out,
    and asked for the manual walkthrough and the cleanup strategy as
    follow-ups.
- **Sideways:**
  - **Checkout not in the database:** the user's first report included
    a successful checkout, but the database had no new order and an
    unchanged cart.
    - Claude checked whether the dev server used another database. It
      didn't: same project, a fixed `BASE_DIR / "db.sqlite3"` path, no
      `.env`, no worktrees, and test sign-in and admin-edit times
      matched the file.
    - So that first checkout never completed in this database. The user
      repeated it, which produced order 157.
  - **Admin trims join dates:** saving a user in the admin cut the
    fractions of a second off `date_joined`. That is one reason the
    cleanup restored the snapshot instead of undoing test rows by hand.
  - **Minor:** `ruff format` reformatted the new test file once. The
    tests passed on the first run.

## 2026-12-05 — Three targeted corrections to the Account Security plan

### Prompts
1. Review plans/account-security.md against prd/account-security-center.md and make three targeted corrections. First, clarify how Phase 2 persists the email claim-cleared notice before SecurityEvent exists in Phase 4. Second, ensure password-change notifications are sent only to verified email addresses. Third, ensure Phase 9 accounts for session key rotation after password changes and removes other tracked sessions after password changes and resets. Preserve the existing ten-phase structure and acceptance criteria, adding or revising criteria only where necessary. Do not begin implementation.
2. Remove-Item ..\account-security-draft.md
3. Append a session log to PROMPTS.md at the repo root, under today's date, newest entry at the top. Record every prompt I gave you this session, in order, including any corrections. End the entry with a short summary: the outcome, any places where I deviated from a recommended answer or asked follow-up questions, and anything that went sideways.

### Summary
- **Outcome:** `plans/account-security.md` was revised in place. It still
  has ten phases, and no existing acceptance criterion was removed. No
  code was written.
  - **Claim-cleared notice:** a new boolean, `User.email_claim_cleared`,
    is added in the Phase 1 migration. Phase 2 sets it in the
    confirmation transaction, and the Security Center reads it. It is
    cleared when the account confirms an address, or in Phase 8 when it
    submits a new one. This is a plan-level choice: the PRD's data model
    does not list the field.
  - **Verified-only notifications:** a new architectural rule. Phase 6
    and Phase 7 criteria now send password-change and reset
    notifications only to a verified address.
  - **Phase 9 sessions:** the `UserSession` row is written after
    `login()` rotates the key, and is updated to the new key after a
    password change. Other tracked sessions are deleted after a change,
    and all tracked sessions after a reset, with no extra event. Four
    criteria were added.
  - **Draft deleted:** `..\account-security-draft.md`, outside the repo,
    was inspected (20 KB, last changed 2026-11-25) and then deleted at
    the user's request.
- **Deviations:** none. All three corrections were directed by the user,
  not chosen from options. One question Claude raised is still open:
  whether email-change notices to the old address should also require
  that address to be verified. It was left unchanged because it was
  outside the requested scope.
- **Sideways:** nothing failed. The deleted draft was outside git, so it
  cannot be restored from version control.

## 2026-11-25 — Design interview and PRD for the Account Security Center

### Prompts
1. /grill-me I want to design an Account Security Center for ThoughtTronix. Customers need to be able to provide an email address when creating an account, change their password, and reset a forgotten password through email. I am also open to recommendations for additional useful account security features. Interview me to establish the requirements and design decisions. Do not create any files or begin implementation yet.
2. I choose option A. Email addresses should be required and unique, with case-insensitive uniqueness. Existing accounts should be preserved during the migration, and any missing or duplicate email addresses should be handled without losing customer data.
3. I agree with options A and D. If duplicate email addresses exist, the migration should stop and identify the affected accounts for manual resolution. Existing accounts without email addresses should retain a NULL value and receive a reminder in the Account Security Center to add an email. These customers should still be able to sign in and shop. Document both behaviors in the PRD.
4. I choose option B. Customers should be able to sign in using either their username or email address. Email matching should be case-insensitive, and existing accounts without an email should still be able to sign in using their username. I also agree with including the customer's username in the password reset email. Ensure that ambiguous login identifiers cannot result in authentication against the wrong account.
5. I choose option A. Usernames must not contain the @ character. If a login identifier contains @, authenticate using the email address; otherwise, authenticate using the username. If existing usernames contain @, stop the migration and identify the affected accounts for manual resolution. I also agree with the proposed safeguards for generic error messages, inactive accounts, and timing protection.
6. I choose option B. Password reset links should expire after one hour, with PASSWORD_RESET_TIMEOUT configurable through .env and a default value of 3600 seconds. Invalid, expired, or previously used links should display a user-friendly message and provide an option to request a new reset link. I also approve using Django's built-in password reset views with custom DaisyUI templates and email text.
7. I choose options B and C. After a password reset, redirect the customer to the sign-in page with a success message requiring them to authenticate using their new password. After a password change, keep the current browser session authenticated while invalidating all other existing sessions. Require the current password when changing passwords through the Account Security Center. Both success messages should inform the customer that other sessions have been invalidated.
8. I choose option B. Customers must verify their email address before using email-based sign-in or password reset, but unverified customers should still be able to sign in with their username and shop normally. Existing customer emails should remain unverified unless ownership was previously confirmed. Development seed accounts may be marked verified for testing. When changing an email address, keep the existing verified address active until the new address is successfully verified. Require the customer's current password to initiate an email address change. Verification links should expire, be single-use, and include a way to request a new link.
9. I choose option B and explicitly approve revising the uniqueness requirement from Question 1. Only verified email addresses should be subject to case-insensitive uniqueness. The first account to successfully verify an email establishes ownership. Other unverified claims to that address should be cleared, and affected customers should receive a notice in the Account Security Center. Email confirmation must be atomic to prevent simultaneous verification requests from assigning the same verified email to multiple accounts. Customers should never receive a server error because of a conflicting claim. Document the revised uniqueness requirement and migration behavior in the PRD.
10. I choose option B. Email verification links should expire after 24 hours, with EMAIL_VERIFICATION_TIMEOUT configurable through .env and a default value of 86400 seconds. Expired, previously used, or invalid verification links should display a user-friendly message with an option to request a new link. I also approve the revised migration behavior for duplicate unverified email addresses and the proposed atomic confirmation process. Password reset links should retain their separate one-hour expiration period.
11. I agree with including features 1–4 and deferring features 5 and 6. The Account Security Center should include security notification emails, rate limiting, the ability to sign out all other sessions, and a security activity log. Rate limiting should prevent brute-force attacks and email flooding without allowing attackers to indefinitely lock legitimate customers out of their accounts. Security activity logs must never contain passwords, authentication tokens, or other sensitive credentials. Two-factor authentication and customer-initiated account deletion should be documented under "Out of Scope / Future Work" in the PRD. Both should be treated as separate features with their own requirements and implementation plans.
12. I believe we have established sufficient requirements and design decisions for the Account Security Center. Please conclude the design interview. Use standard Django conventions and reasonable defaults for any remaining minor decisions. Do not create the PRD, implementation plan, or modify any project files yet.
13. Get-ChildItem .claude\skills
14. /to-prd
15. I have reviewed the PRD and approve the rate limits, Security Center URL, and 20-event activity history defaults. Correct the session invalidation mechanism so that other sessions can be invalidated without changing the password. Email change notifications sent to the old address should provide instructions for contacting staff if the change was unauthorized. Document signup email availability feedback as an exception to enumeration resistance. Update the PRD only. Do not expand the scope, create an implementation plan, or implement any features.
16. Append a session log to PROMPTS.md at the repo root, under today's date, newest entry at the top. Record every prompt I gave you this session, in order, including any corrections. End the entry with a short summary: the outcome, any places where I deviated from a recommended answer or asked follow-up questions, and anything that went sideways.

### Summary
- **Outcome:** A ten-question design interview produced
  `prd/account-security-center.md`, which was then revised once after
  review. No code, migrations, or implementation plan were written.
  - **In scope:** verified email, sign-in by username or verified email,
    password reset and change, notification emails, rate limiting, "sign
    out other sessions", and a security activity log.
  - **Deferred:** two-factor authentication and account deletion, each to
    get its own PRD.
- **Deviations:**
  - **Existing emails:** I recommended marking them verified during the
    migration. You chose to keep them unverified unless ownership was
    already confirmed, which in practice means all of them; only seed
    accounts are verified. You accepted the consequence that customers
    who forget their password need staff help until they verify.
  - **Email uniqueness:** the Question 8 answer explicitly revised the
    Question 1 decision. Only verified emails must be unique, and the
    first account to verify an address owns it. As a result, duplicate
    unverified emails no longer stop the migration.
  - **Requirements you added beyond the recommendations:**
    - Changing email requires the current password.
    - Email confirmation is atomic and never produces a server error.
    - Rate limiting must never lock a customer out indefinitely.
    - The activity log must never hold credentials.
  - **Question 11 (rate-limit storage and limits):** asked but never
    answered, because you ended the interview there. The PRD used my
    recommended defaults (counts from `SecurityEvent` rows, limits keyed
    on account plus IP or IP alone), plus defaults for the
    `/accounts/security/` URL and the 20-event history. You approved all
    of them after review.
  - **Side request:** listing `.claude\skills` showed a `handoff` folder
    that didn't appear in the session's skill list.
- **Sideways:**
  - **"Sign out other sessions" was designed wrong.** The interview
    summary and the first PRD said it would use Django's session auth
    hash. That hash comes from the password hash, so it can't sign out
    other sessions without a password change. You caught it in review.
    The PRD now uses an explicit `UserSession` tracking model, which the
    active-sessions list already needed. It notes that sessions started
    before the feature ships can't be signed out this way.
  - **The email-change notification pointed to password reset.** That
    could send the reset link to an address an attacker already
    controls. Your correction changed it to give staff-contact
    instructions.
  - **Signup contradicted the account-hiding rule.** Its "already
    verified on another account" message revealed that an account
    exists, which went against the PRD's own rule of never revealing
    accounts, and the PRD didn't mention it. It's now documented as a
    deliberate exception, and the PRD notes the same disclosure on the
    email-change form.

## 2026-11-15 — Implement product images (Phases 1–5) and fix the 21 stale coupon-era tests

### Prompts
1. Follow the approved implementation plan, beginning with Phase 1.
2. Phase 1 browser verification passed. Seraphine's uploaded image appears correctly. Proceed with Phase 2 of plans/product-images.md.
3. Proceed with Phase 3 of plans/product-images.md
4. Proceed with Phase 4 of plans/product-images.md
5. Proceed with Phase 5 of plans/product-images.md.
6. Now investigate the 21 remaining pre-existing coupon test failures. Identify their root causes and fix them without weakening the tests or changing intended coupon functionality. Keep these changes separate from the product-image feature. Run the full test suite and Ruff checks. Do not commit or push anything yet. Stop and report the results.
7. Append a session log to PROMPTS.md at the repo root, under today's date, newest entry at the top. Record every prompt I gave you this session, in order, including any corrections. End the entry with a short summary: the outcome, any places where I deviated from a recommended answer or asked follow-up questions, and anything that went sideways.

### Summary
- **Outcome:** All five phases of `plans/product-images.md` are
  implemented, and nothing is committed yet.
  - **Phase 1:** added Pillow, the media settings, the `Product.image`
    field, `display_image_url`, square navy frames on the storefront, a
    form that accepts file uploads, and the `media_root` /
    `make_image_upload` test helpers.
  - **Phase 2:** the upload rules live in `products/validators.py`. A
    small new file, `products/fields.py`, puts the readable "isn't a
    usable image" message (and the `accept` file-type list) into both the
    back-office form and the Django admin.
  - **Phase 3:** new uploads become 800×800 navy-padded WebP files in
    `Product.save()`. Old files are deleted only after the database
    commits, using `transaction.on_commit` and a `post_delete` receiver.
  - **Phase 4:** an image preview on the edit page and a thumbnail column
    in the product list.
  - **Phase 5:** 12 seed images live in `products/seed_images/`, and the
    seed attaches them. The `product-images/` folder and the zip were
    deleted, and the docs were updated.
  - **Coupon follow-up:** root causes found and fixed for the 21 old test
    failures:
    - 20 came from three hand-built `Order` test helpers that were missing
      the required `subtotal` field;
    - 1 was an outdated test still expecting the core platform's "accept
      and ignore" coupon placeholder, replaced by two tests of the current
      coupon behaviour;
    - Ruff's one `DJ012` error and two formatting issues in `orders/`.

  Final state: 259 passed, 0 failed; Ruff check and format are clean
  across the repo.
- **Deviations:**
  - At the end of Phase 1, and again at the end of Phase 4, Claude
    recommended fixing the old coupon tests before continuing. The user
    went ahead with the next phases instead, then asked for the coupon fix
    as a separate task at the end (prompt 6).
  - Claude also asked whether the list thumbnail should repeat the product
    name as `alt` text, and whether Django's file-extension check should
    be turned off. Both were left at Claude's defaults (empty `alt`;
    extension check kept), because the user didn't answer either.
- **Sideways:**
  - The suite was already red on a clean `main` before any work started:
    23 failures from the coupons homework, which had updated neither the
    tests nor the seed. Claude reported this at Phase 1 and held each
    image phase to "no new failures" until prompt 6.
  - The seed command itself crashed for the same `subtotal` reason. It was
    fixed in Phase 5 because the plan's seed checks needed it. That fix
    sits in `seed.py` next to the image changes, so the two features can
    only be committed separately by splitting that file (for example with
    `git add -p`).
  - The plan said to append a `PROMPTS.md` entry in Phase 5, but this
    file's rule is "only by that prompt, never unprompted". Claude
    followed the file's rule and waited for prompt 7.
  - The first `ruff format .` (Phase 1) reformatted two unrelated `orders/`
    files. They were reverted, and later runs were limited to the feature's
    files.
  - Phase 2: the decompression-bomb rule has two levels in Pillow, a
    warning and an outright refusal. When Pillow refused outright,
    Django's own image check hid the reason, so the rule needed extra
    handling in `ProductImageFormField.to_python`.
  - Phase 3: a test from Phase 2 (`test_already_committed_files_are_skipped`)
    would have passed for the wrong reason once processing existed. It was
    rewritten to write its bad file straight to storage.
  - Phase 3: the first failed-save test couldn't tell "delete after
    commit" apart from "delete immediately". A rolled-back-transaction
    test was added, and both were checked against a deliberately broken
    version that deletes immediately; the tests caught it.
  - Phase 4: a rejected upload would have made the edit-page preview show
    a broken link to the refused file. The preview now reads the product
    as saved in the database. While checking that test with a deliberately
    broken version, Claude's restore step first copied from the wrong
    backup location, so the broken line stayed in `products/views.py`
    until a grep caught it. It was then restored from the correct backup.
  - A redundant second full-suite run timed out into the background and
    was stopped.

## 2026-11-15 — Plan product images with a `/grill-me` design interview (no implementation)

### Prompts
1. /grill-me I want to add product images to the ThoughtTronix Store. Marketing provided 13 PNG images in the product-images/ directory at the repository root. Employees need to upload and manage product images through the existing back office. Every product must display its uploaded image when available, or the existing placeholder otherwise. Invalid or unusable image uploads must be rejected with a clear, readable error message. Catalog pages should remain fast, and product images should look consistent. Interview me about the design decisions we need to make before implementation.
2. A. One image per product, using an optional ImageField on the existing Product model. I want to keep the implementation simple and use the existing back-office form. Products without uploaded images should continue displaying their category placeholders.
3. D. Process images once on upload and use CSS object-cover as a safety net.
4. D. Don't crop the product images. Preserve their original aspect ratios and fit them inside a consistent 800x800 canvas with neutral padding. Save the optimized result as WebP.
5. B, using #141824 to match the existing placeholders and dark storefront. Yes I want comparison previews
6. B
7. If we choose B, ensure that: Existing images aren't reprocessed when unrelated product fields change. Invalid uploads produce readable validation errors rather than server errors. Processing failures don't leave partially saved products or broken image references. The implementation doesn't introduce unnecessary complexity or violate our CLAUDE.md architecture rules. Tell me whether B is still the best choice after inspecting those details. Do not implement anything yet.
8. A. Put the shared image validation rules on the Product model's ImageField so both the back-office form and Django admin enforce them.
9. B+D
10. D. Include the marketing images in the seed data.
11. A. Assign the SoulSear image to SoulSear Mark II.
12. A. Use "SyncRest GPT No Text.png" for the SyncRest product.
13. A. Display product images on catalog cards, product detail pages, and in the back office (list thumbnails and edit previews).
14. Yes. Write prd/product-images.md and plans/product-images.md using the same conventions as the existing project documentation. Also create HANDOFF.md It should summarize our agreed decisions, implementation phases, important files, testing requirements, and any unresolved questions. Do not implement the feature yet. Do not delete the original ZIP or modify .gitignore yet. We can handle those changes during implementation after reviewing the plan. Once the documents are complete, report which files were created or modified so I can review them before starting a fresh Claude Code session.
15. I approve the PRD, implementation plan, and HANDOFF.md. Resolve the remaining questions using these decisions: Provide readable invalid-image errors in both the back office and Django admin. Use Pillow's decompression-bomb protection. Display complete placeholders without cropping. Use WebP quality 82. Keep the 10 MB upload limit. Keep existing image filenames when product slugs change. Apply EXIF orientation correction. Use the first frame of animated images. Update the documents only where needed. Then add an entry to PROMPTS.md documenting this /grill-me planning session, following the existing format. Do not implement the feature yet. Do not modify application code, the ZIP, or .gitignore. Do not commit yet. Report the final git status.

### Summary
- **Outcome:** A 12-question design interview for product images,
  answered one question at a time, each with options and a
  recommendation. Agreed: one optional `ImageField` on `Product`;
  uploads validated by model-field validators (PNG/JPEG/WebP, at most
  10 MB, at least 400 px, decompression-bomb guard), so the back office
  and the admin share them; each new upload processed once in
  `Product.save()` into an 800×800 WebP padded with `#141824`, no
  cropping; old files deleted after commit. The back office gets an edit
  preview and list thumbnails, and 12 Marketing images go into the seed
  under slug file names. Wrote `prd/product-images.md`,
  `plans/product-images.md` (five phases), and `HANDOFF.md`. After the
  user's review, the documents were updated with the user's answers to
  the six open questions. No application code, settings, `.gitignore`,
  or the ZIP were changed; nothing was committed.
- **Deviations:** The user took the recommended option on 10 of 12
  questions. Two exceptions:
  - Image shape: the user chose no-crop padding onto an 800×800 canvas
    over the recommended 1:1 center crop.
  - Where processing lives: the user asked whether `Product.save()`
    (option B) could meet four conditions, instead of the recommended
    `Product.set_image()` method. Inspection found `Product` is
    registered in the Django admin, so Claude agreed that B was better.
    That also changed an earlier answer: the validation rules moved
    from `ProductForm.clean_image` onto the model field (prompt 8).

  Follow-ups: the user asked for padding-color comparison previews
  (prompt 5) and, at the end, gave final decisions on the six open
  questions (prompt 15).
- **Sideways:**
  - Pillow isn't a project dependency yet. The comparison previews were
    rendered with a throwaway `uv run --no-project --with pillow` script
    in the session scratchpad, so `pyproject.toml` and `uv.lock` were
    left untouched. The contact sheet confirmed navy padding blends into
    the dark marketing images, while white looks out of place.
  - Several Marketing file names didn't map cleanly to products: two
    SyncRest versions, three possible SoulSear products, and "MindSync
    GPT 2". They were resolved as their own questions instead of being
    guessed.
  - The first PRD draft said the seed ran "validation-free" processing,
    which was unclear. It was reworded during drafting to explain that
    the seed saves models directly, so the validators don't run there.
  - The first attempt to insert this entry failed because it was
    anchored on the wrong text. Nothing was written; it was retried
    anchored on the previous entry's heading.

## 2026-11-08 — Add `Product.is_featured`, a back-office toggle, and a storefront "Featured" badge

### Prompts
1. add an is_featured field to products. It is a boolean and defaults to not-featured, so existing products stay unfeatured.
2. apply the migration
3. verify in the browser
4. load it again
5. it says forbidden
6. it still says 403 forbidden
7. I don't see any featured options on the site
8. I should be able to edit a product and have a featured checkbox
9. Now add a featured badge. A featured product shows a "Featured" badge in two places: the catalog listing and the product detail page. Both places must show it.
10. Append a session log to PROMPTS.md at the repo root, under today's date, newest entry at the top. Record every prompt I gave you this session, in order, including any corrections. End the entry with a short summary: the outcome, any places where I deviated from a recommended answer or asked follow-up questions, and anything that went sideways.

### Summary
- **Outcome:** Added `is_featured = BooleanField(default=False)` to
  `Product` with migration `products/0003_product_is_featured` (applied
  locally; every existing product is unfeatured). Added `is_featured` to
  the back-office `ProductForm`; it renders as a DaisyUI toggle beside
  "Is available", like every other checkbox in the back office. Added a
  solid `badge-accent` "Featured" badge to the catalog cards and the
  product detail page. New tests: one covers saving the flag through the
  back-office edit form, and two check the badge on both pages, shown
  when featured and hidden when not. Suite: 167 passed; ruff clean.
- **Deviations:** After prompt 7, Claude offered three places to surface
  the field (back-office form, back-office list badge, storefront) and
  recommended the first two. The user asked for only the back-office
  form checkbox (prompt 8). Later the user put the badge on the
  storefront catalog and detail pages (prompt 9), not on the back-office
  list. Prompts 4–7 were follow-ups after the browser check didn't show
  what the user expected.
- **Sideways:**
  - Claude in Chrome wasn't connected, and no headless browser was
    installed. "Verify in the browser" (and "load it again") was done
    instead with `curl` against the live dev server, logged in to the
    Django admin. Claude reported that it wasn't a real browser check.
  - The first round only added the model field. It appeared in the
    Django admin and nowhere else on the site, which led to prompt 7.
    Claude had mentioned this in its first reply, but the user expected
    to see the field on the site.
  - The user got 403s on the Django admin change page. The server log
    showed the browser was logged in as `employee`, a staff user with no
    model permissions (the project uses no Groups). Claude then told the
    user to visit `/admin/logout/`, which was wrong: Django 5+ logs out
    only via POST, so the GET returned 405 and the 403 persisted
    (prompt 6). Fixed by pointing to the admin's Log out button or a
    private window.
  - The dev server had been started with `--noreload`, so it had to be
    restarted to pick up the form change.
  - Claude's attempt to log in as `employee` with `curl` failed. The
    password extraction from `seed.py` was guessed wrong. Verification
    was redone as `admin`.
  - The compiled Tailwind CSS didn't include `badge-accent`, because the
    server ran without the Tailwind watcher. Caught by grepping the
    stylesheet, and fixed with `tailwind build --force`.
  - To check the badge live, Claude briefly set Calm Collar (pk 18) to
    featured in the local database, then set it back.
