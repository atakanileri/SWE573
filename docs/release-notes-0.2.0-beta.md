# 0.2.0-beta

Suggested description for the GitHub pre-release. Tag: `milestone-2`. Mark it as a pre-release.

Live site: <https://indigenous-crafts-69l9.onrender.com>
Swagger: <https://indigenous-crafts-69l9.onrender.com/docs>
Test login: `atakan@example.com` / `password` (this account is the admin)

## Requirements this release covers

A logged-in person can browse published crafts, open one, search, and filter by an official category or tag. They can publish a craft with the required text fields and a location, save a private draft and publish it later, and edit or delete their own posts. They can favorite a post.

They can pick a tag or category from the official list, or propose a new one. A proposal stays pending until an admin approves it. The demo account is that admin. An admin can also add a name straight onto the list, or reject a pending one.

A logged-in person can report a published post once, with a reason and a written explanation. The demo admin can dismiss that report, or hide the post and later restore or delete it. Hiding sets `crafts.status` to `hidden`. The report row is deleted when it is resolved, because the `reports` table has no status column. ADR 009, merged in pull request #22.

Passwords are hashed. The public site is HTTPS. Craft routes require a login token. A craft response does not include the author's email. Drafts are visible only to their author.

The app runs with Docker Compose locally (SQLite) and as a Docker image on Render (Postgres). Pytest covers the API. The README explains how to run it.

The status of each requirement, with links, is in `reports/m2_ileri.md`.

## Known limitations

- Email verification is stubbed. Register marks the account verified and says so in the response. There is no password-reset email.
- A photo is an optional URL. Publishing does not require one, and there is no upload. The page shows a grey placeholder when the URL is empty. FR-23 is still open.
- The location on a post is text, plus an optional latitude and longitude. The page draws the mockup's grey grid and a pin. A real map is issue #18 and is not in this release. Publishing without a location text is rejected.
- Users can report a published post, and the admin can dismiss, hide, restore, or delete. Resolved reports are not kept. There is no history of a dismissed report. The "one open report" rule is enforced in the route. A unique constraint is declared for a new database, and `create_all` will not add that constraint to the `reports` table that is already on Render.
- There are no traffic numbers. Issue #17 is not started. The orange counter is a demo button, not analytics.
- Official tag and category names are not renamed or deleted. Posts store the name as text.
- There is no screen to appoint a second admin. Startup inserts the `admins` row for the demo account.
- The database is not backed up on a schedule. On Render the free Postgres database expires, and the free web service sleeps after a period with no visitors. ADR 007.
- Startup uses `create_all`. A new table is created. A new column on an existing table is not added. See `docs/design.md`.
- The page at `/docs` still says version 0.1.0. The release name is this tag. Application code was not changed for the docs.
- Phone layout and accessibility are only partly checked. There is no automated browser test. Image resizing is not implemented.
- Preview is a button on the form. It does not call the API.
