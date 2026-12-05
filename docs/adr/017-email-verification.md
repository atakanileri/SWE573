# ADR 017 — Email verification

Status: accepted (December 2026).

ADR 003 left email verification as a stub: register set `email_verified` and said so in the response. This note is the real check. ADR 015 is multipart crafts and ADR 016 is category fields, so this one is 017.

## What I had to decide

FR-01 says a person verifies their email before they can log in. FR-30 is the shape of that check: a one-time link, 24 hours, a resend that waits a minute, and nobody who already has an account gets locked out.

The deployed database is Render Postgres. Startup only runs `create_all`. That creates a table that is missing. It does not add a column to `users`, and `users` already has rows. The `email_verified` column is already on that table from the first deploy. I cannot trust a new column, and I did not want to depend on changing the old one.

## What I picked

A new table, `email_verifications`. One row per account that registered after this change.

- `user_id` points at `users`. One row per user.
- `token_hash` is the SHA-256 of a random token. The email contains the token. The database does not.
- `expires_at` is 24 hours after the link was created.
- `verified_at` is empty until the link is opened, then it is the time it was opened.
- `sent_at` is when the last email was sent. Resend refuses another one until a minute has passed.

Register creates the user and a pending row. It does not create a session. Login loads the user, checks the password, then calls `is_verified`. That function is: no row means verified, a row means verified only when `verified_at` is set. The seeded accounts, the admin, and anyone who registered before this table have no row, so they can still log in. That includes the demo login from `DEMO_EMAIL` and `DEMO_PASSWORD`.

Opening `GET /verify-email?token=...` finds the row by the hash, refuses the link if it is past `expires_at`, sets `verified_at`, and clears `token_hash`. The same link does not work a second time. The response is a short page in the Weft colours, with a link back to log in.

`POST /api/auth/resend-verification` takes an email. A missing account is 404. An account that is already verified (no row, or `verified_at` set) is 400. A second request inside a minute is 429. Otherwise it writes a new token, so the previous link stops working, and sends again.

The message is sent with `smtplib` on port 587 using STARTTLS. The variables are `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, and `APP_BASE_URL`. If `SMTP_HOST` is empty, nothing is sent and the link is written to the log. That is how local runs and the tests open the link. The password is not written to the log.

The old `users.email_verified` column stays. Login does not read it. Register still sets it to false, and a successful link sets it to true, so a person looking at the row is not misled. The decision is the new table.

The login page no longer shows the demo account, a prefilled password, or a note that verification is skipped. There is no password-reset flow, so the page does not mention one. It does have a resend link.

## Why

This is the same rule as the admin flag (ADR 008) and the later tables. A new table appears on Render the next time the app starts. A new column on `users` would exist in a fresh SQLite file and be missing on the database that is already running.

Treating "no row" as verified is what keeps the grader's login working without a migration that updates every existing user. New registrations are the only ones that get a pending row.

Hashing the token means a copy of the database does not contain a working link. The session token is still stored as itself (ADR 003). I hashed this one because it arrives in an email and sits in a log on a laptop.

Logging the link when SMTP is unset means I can demonstrate the flow in class without an email account, and the tests can read the link from the log. Putting the token in the JSON response would skip the check whenever someone forgot `SMTP_HOST` on Render.

## What else I thought about

Using the existing `email_verified` column as the only check. It is already on the live table, and new rows can set it to false. I did not. A later reader would have two stories for the same flag, and the "no row means verified" rule is the one that matches every other feature in this repo: new fact, new table.

`ALTER TABLE` at startup to add a column. Postgres can do that. SQLite in the tests would need a different statement. One way to add something (`create_all` and a new table) is easier to explain than two.

A signed token with no database row, the way some sites put the expiry inside the link. Then I could not invalidate the old link when someone asks for a new one, and I would have nothing to point at in the database.

Returning the token from register when SMTP is off. Convenient for a test. It would also let a deployed site with a blank `SMTP_HOST` hand the link to whoever called register. The log is enough for the tests.

A forgot-password email. FR-03 asks for it. This change does not build it, and the login page does not pretend the button exists.

## What I might regret

The link in the log is a working token for 24 hours. That is acceptable on a laptop. On Render the log is not the place a stranger reads, and with SMTP set the link is only in the email. I should not leave `SMTP_HOST` empty on the public site.

`sent_at` is one column. Two browsers clicking resend at the same moment could both pass the minute check. I did not add a lock. One person, one button, is the case this is for.

Clearing `token_hash` after a successful open means a second click says the link is not valid, even though the account is already verified. The first page already said they can log in. I would rather that than leave a working token in the table.
