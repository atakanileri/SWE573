# Design — Milestone 2

This is the design of the system as it runs for the 0.2.0-beta release, plus later work: analytics (ADR 010), photos (ADR 011), stories and comments (ADR 012), and the map (ADR 014). The longer "why" notes are the ADRs in `docs/adr/`. The folder-by-folder guide is still `docs/prototype-guide.md`.

Diagrams are separate files, so this page only links to them:

- [Components](diagrams/architecture.md)
- [Tables](diagrams/data-model.md)

The screen layout follows the mockup image at `docs/mockup.png`.

## Components

One Python process does both jobs. FastAPI (`backend/app/main.py`) serves the HTML page and the JSON API. The browser calls `/api/...` on the same origin, so there is no second server and no CORS setup. That choice is ADR 001 and ADR 004.

The page is three files in `frontend/`: `index.html`, `styles.css`, and `app.js`. There is no frontend build. `app.js` keeps the login token in `localStorage` and sends it as `Authorization: Bearer ...`.

The API is split by topic under `backend/app/routers/`:

- `auth_routes.py` — register, login, logout, who am I
- `crafts.py` — the feed, one post, create, update, delete, favorite, report
- `images.py` — upload, serve, reorder, and delete craft photos
- `contributions.py` — stories and comments on a published post
- `proposals.py` — propose a tag or category, approve, reject
- `moderation.py` — the admin report queue, hide, restore, delete
- `analytics.py` — one visit row, and the admin traffic numbers
- `health.py` — `GET /health`

SQLAlchemy sits between those routes and the database (`backend/app/database.py`, `backend/app/models.py`). Pydantic models in `schemas.py` are the JSON that `/docs` shows. A craft response has `author_name`. It does not have the author's email.

Docker is the way to start that one process. Compose is a single service and a SQLite file on a volume (ADR 006). Render runs the same image and points `DATABASE_URL` at Postgres (ADR 007).

## Data model

The tables are `users`, `sessions`, `email_verifications`, `crafts`, `craft_details`, `craft_parts`, `craft_locations`, `craft_images`, `craft_stories`, `craft_comments`, `favorites`, `reports`, `vocabulary`, `admins`, and `visits`. The picture is in [the data model diagram](diagrams/data-model.md). An older database may still have a `counter` table from the demo button. The app does not read it, and startup does not drop it.

A person has an email, a display name, and a password hash. Whether they may log in is a row in `email_verifications`, not a new column. No row means the account already existed and can log in. A pending row means they still have to open the link. ADR 017. The old `email_verified` column stays on `users` because it was already there. Login does not read it.

A session row is the login token and an expiry (7 days). Logout deletes the row.

A craft stores the post: title, description, category, tags (JSON), dimensions, colors, tools, backstory, optional note, location text, optional latitude and longitude, optional image URL, and `status`.

Colors stay that one text column. The form's color picker writes a readable name and a hex into it, for example `clay #c2755a`. Typed words stay valid. Nothing new is added to the table. ADR 018.

A pin or an area is a row in `craft_locations` (`mode`, `radius_km`), one per craft. The center stays in the latitude and longitude columns that were already on `crafts`. Posts saved before that table, if they have coordinates, are shown as a pin. ADR 014.

### Size, pattern, and video are a second row

Height, width, depth, diameter, unit, pattern, and a YouTube link are columns on `craft_details`, one row per craft. `create_all` creates that table on the database that is already deployed. The text column `crafts.dimensions` stays. A new post writes a short line there, such as `120 × 180 cm`. A post from before this table has no detail row, and the page shows that old text. Publishing needs a unit (`cm`, `mm`, `m`, or `inch`) and either height and width, or a diameter. Depth is optional. Publishing also needs at least one uploaded photo. ADR 013 is the note.

### Parts are their own rows

A craft made of more than one piece can list those pieces. Each row in `craft_parts` is a name, a material, a color, and a short detail, plus `position` so the page keeps the order the poster typed. A craft with no rows there is one piece and publishes as before. Parts are not required. `create_all` creates the table. It would not add a column on `crafts`. ADR 015 is the note for issue #27. The form block is its own section, and the list code is `frontend/parts.js`.

### Drafts use the status field that was already there

`status` is `published`, `draft`, or `hidden`. A draft is the same `crafts` row before it is published. A hidden post is one an admin took out of the feed after a report. There is no drafts table and no extra column. Search, the public feed, and the category and tag filters skip drafts and hidden posts. The author lists drafts with `mine=true` and `status=draft`. Publishing is a PUT of that same id. If the required fields are still missing, the response is 422 and the saved draft is left as it was. The author cannot PUT a hidden post back to published. Restore is an admin route.

ADR 005, in the follow-up for issue #14, records why a draft stayed a status value. ADR 009 records the same choice for `hidden`.

### Reports reuse the row, and hide reuses status

An open report is a row in `reports`. That table has been in the database since the prototype. It has no status column, because `create_all` would not add one on Render. Dismiss deletes that one row and leaves the post published. Hide sets `crafts.status` to `hidden` and deletes every open report on that post. One person can have one open report on a post. A second is 409. The route does that check. A unique constraint is declared for a brand-new database. `create_all` will not add the constraint to the table that is already on Render, so the route check is the one that matters there.

The admin routes live in `backend/app/routers/moderation.py`:

- `GET /api/admin/reports`
- `POST /api/admin/reports/{id}/dismiss`
- `POST /api/admin/reports/{id}/hide`
- `GET /api/admin/hidden`
- `POST /api/admin/crafts/{id}/restore`
- `DELETE /api/admin/crafts/{id}`

Filing a report is still `POST /api/crafts/{id}/reports`. Listing your own is `GET /api/reports`. Anyone who is not an admin gets 403 on the admin routes. The demo account is the admin.

This is issue #16, merged in pull request #22 (feature commit `46f2bbf`), ADR 009. The milestone report marks it completed and assumes the live site is serving that commit before the release tag. Just after the merge, the public OpenAPI did not list the admin routes yet.

### Tags and admins are new tables

Categories and tags are rows in `vocabulary`. `kind` is `category` or `tag`. `status` is `official`, `pending`, or `rejected`. `name_key` is the lowercase form, so "Pottery" and "pottery" cannot both exist. The craft still stores the chosen name as text. Approving a proposal does not alter `crafts`.

Who is an admin is a row in `admins`, one per user. The demo account gets that row on startup. Register does not make someone an admin.

ADR 008 is the note for issue #15.

### Photos are a new table

A published post needs at least one uploaded photo. The bytes live in `craft_images` (`position` 0 is the cover), not on the web server's disk. A post holds at most seven, each jpeg, png, or webp and at most 2 MB. `image_url` stays as a fallback when a post has no upload. The routes are in `backend/app/routers/images.py`. ADR 011 is the note for issue #25.

### Stories and comments are two new tables

On a published post, a logged-in person can add a story or a comment. A story is their own experience with that craft, or a similar one. A comment is an ordinary note. The author's backstory stays the `backstory` column on `crafts`. It is still required to publish, and these routes do not write it.

The rows live in `craft_stories` and `craft_comments`. Each row is `craft_id`, `author_id`, `body`, and `created_at`. There is no parent id, so neither list has replies. The lists are newest first. The person who wrote a row can delete it. An admin can delete any. A draft does not take stories or comments.

These are new tables on purpose. `create_all` creates a table that is missing. It would not add a column on `crafts` on the Render database. ADR 012 is the note for issue #28. The routes are in `backend/app/routers/contributions.py`.

### Category fields are a new table

When the poster picks Textiles, Pottery, Carving, Jewelry, Painting, Embroidery, or Metalwork, the form shows three optional dropdowns for that category. Other reveals a short text box. Empty answers do not block publishing. The filled ones are shown on the post.

The rows live in `craft_category_fields`: `craft_id`, `field_key`, and `value`. They are not columns on `crafts` or on `craft_details`. The form block is `frontend/category-fields.js`, separate from the size section. ADR 016 is the note for issue #29.

### Visits are a new table

A visit is a row in `visits`: a short page name and `created_at`. There is no IP address and no user id. `POST /api/visits` writes the row and does not need a login. `GET /api/admin/analytics` is admin only and returns visits, new users, and new published posts, each as a total plus the last 7 days and the last 30 days. It also returns `days`, one object per UTC date for the last 30 dates, with zeros on quiet days. The page draws that list as an inline SVG. Drafts and hidden posts are not counted. ADR 010 is the note for issue #17.

## Why features add a table or reuse a field

Startup creates tables with SQLAlchemy `create_all`. That creates a table that is missing. It does not add a column to a table that already exists. The live site is Render Postgres, and that database already has `users` and `crafts` from the first deploy.

So a new column, such as a `role` on `users` or a new flag on `crafts`, would show up in a fresh SQLite file and would stay missing on the deployed database until someone dropped it. The rule for this release is: a new idea is a new table, or it reuses a column that is already there. Drafts reused `status`. The color picker reuses `crafts.colors` (ADR 018). Tags, the admin flag, visits, photos, stories, comments, structured size (`craft_details`, ADR 013), the map's pin-or-area choice (`craft_locations`, ADR 014), craft parts (`craft_parts`, ADR 015), category-specific answers (`craft_category_fields`, ADR 016), and email verification (`email_verifications`, ADR 017) are new tables. `constants.py` is only the starter list copied into `vocabulary` when a name is missing. The same startup step makes sure the demo account has an `admins` row, including when the sample crafts are not inserted again.

`database.py` says the same thing at the top of the file. ADR 007 is where the deploy decision is written, including the choice not to add Alembic yet. Deleting the local file, or the Render database, is how a real column change would be applied while the data is still sample data.

## What a publish does

`docs/prototype-guide.md` walks a click down to the database. The short version: the form sends `POST /api/crafts`, FastAPI checks the JSON shape, `get_current_user` loads the session, `check_rules` checks the official names and the required fields, then the row is committed. Publishing also needs at least one photo already uploaded to `craft_images`. `image_url` is only a fallback when that table has no row for the post.

## What this design leaves out

These are still requirements, and they are not in this design as built features:

- Password reset. Email verification is built. ADR 017. ADR 003 is the earlier stub.
- Scheduled database backups. ADR 006 and ADR 007.
- Renaming or deleting an official tag. Posts already store the text. ADR 008.

Example requests and responses for login, creating a craft, and proposing a tag are in `docs/api-examples.md`.
