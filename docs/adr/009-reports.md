# ADR 009 — Reporting a post

Status: accepted (November 2026).

## What I had to decide

Issue #16: a logged-in person reports a published post, and an admin reviews it. They can dismiss the report, or hide the post and later restore or delete it.

The prototype already saved a report. `POST /api/crafts/{id}/reports` writes a row, and `GET /api/reports` lists the ones the current user sent. There was no admin queue. The `reports` table is `craft_id`, `reporter_id`, `reason`, `details`, and `created_at`. It has no status column.

The deployed site is Render Postgres. Startup only runs `Base.metadata.create_all`. That creates a table that is missing. It does not add a column to a table that already has rows. `reports` is already in the model that has been deployed, so that table is already there. `crafts.status` is already a column. It is `published` or `draft`.

## What I picked

No new columns, and no second reports table.

- An open report is a row in the existing `reports` table. Dismiss deletes that one row and leaves the post published. The same person can report it again after that. Hide deletes every open report on that post, because the post is no longer public.
- Hiding sets `crafts.status` to `hidden`. Restoring sets it back to `published`. The column was already there for drafts. A new value is not a new column, so the running Postgres picks it up with no migration.
- One open report per person per post. The route looks for a row and returns 409 if it finds one. The model also declares a unique constraint, for a database that is created from scratch (tests, a new SQLite file). `create_all` will not add that constraint to the table that is already on Render, so the route check is the one that matters there.
- The admin routes are under `/api/admin/`. Who is an admin is the same as tag approval: a row in `admins`, which the demo account has. Anyone else gets 403. `GET /api/auth/me` already returns `is_admin`, and the Reports item in the account menu uses that.
- A hidden post is left out of the feed, search, favorites, and the author's own list. Opening it by id is a 404 unless the caller is an admin. The author cannot PUT it back to published. That would undo the hide. Restore is its own admin route.

The Report button on the post page was already there. It still sends `reason` and `details`.

## Why

This is the smallest change that survives a deploy onto the database that is already running. A `status` column on `reports`, or a new `hidden` column on `crafts`, would exist in a fresh SQLite file and be missing on Render. The next query that selected the new column would error.

Reusing `reports` keeps the button that is already on the page pointed at the same route. Reusing `crafts.status` is the same idea as drafts: the column was already there, and the meaning of one more value is easy to explain.

Deleting the row, instead of marking it resolved, is how "open" stays honest without a status column. If the row is there, it is open. If it is gone, an admin has dealt with it.

## What else I thought about

A `status` column on `reports` (`open`, `dismissed`). That is the shape I would pick on an empty database. It is also the column `create_all` would not add, which is the failure this issue asked me to avoid.

A new table, for example `report_decisions`, with one row per resolution. `create_all` would create it on Render. It would keep a history. This requirement does not ask for a history, and a second table next to `reports` is more to explain than the feature needs.

Letting the author unhide a post by editing it. Hide would not stick. Restore stays an admin action for that reason.

Replacing `reports` with a new table that has a status column from the start, and leaving the old table unused. That works on Render, and it leaves a dead table. The old table already has the fields a report needs.

## What I might regret

Resolved reports are gone. I cannot later show "dismissed last Tuesday". If a history is needed, it has to be a new table, not a column on `reports`. There is still no screen to appoint a second admin. That is the same limit as ADR 008. The demo account is the admin the grader can log in as.
