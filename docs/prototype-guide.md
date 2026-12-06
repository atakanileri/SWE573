# Prototype guide

This is the first working cut of the Indigenous Crafts & Arts site for SWE 573. It is meant to be small enough that I can explain every part of it. The requirements, user stories and stakeholder notes in this same `docs/` folder are still the full project. This prototype only covers a slice of them.

The Milestone 2 design note is `docs/design.md` (the diagrams are linked from there). The test plan is `docs/test-plan.md`.

## What you can do in it

Log in, see the sample crafts in a masonry grid, open one, search, filter by category or tag, favorite, report, and publish a new craft or save a draft. The size of a new post is height and width, or a diameter, plus a unit. Depth can be left empty. Pattern text and a YouTube link are optional. You can also propose a tag or category. It stays pending until an admin approves it. The demo account reviews reports from **Reports** in the account menu: dismiss one, or hide the post and later restore or delete it. The same account opens **Traffic** and sees visits, new users, and new published posts. A draft only needs a title. It shows under **My drafts** for the author, and it is left out of Browse and Search until it is published with the required fields filled in. Publishing needs at least one photo, and a size (height and width, or a diameter, plus a unit). Drag photos onto the form or choose files (up to seven, jpeg, png, or webp, 2 MB each). They are stored in the database. Hover a photo on the form or on the post and a round lens follows the cursor. See `docs/adr/011-craft-images.md`. On a published post, anyone logged in can add a story or a comment. See `docs/adr/012-stories-comments.md`. Picking a category on the form shows a few optional dropdowns for that category. Other opens a short text box. The answers show on the post and are not required to publish. See `docs/adr/016-category-fields.md`. The old **API counter** routes are a separate toy endpoint so a request can be shown reaching the database. They are not the traffic numbers.

## What is deliberately not here

I left these out so the prototype stayed a prototype.

- No following, no notifications, no "regions" feature. The requirements don't ask for those.
- No password reset email. A new account does verify its email before login. See `docs/adr/017-email-verification.md`.
- The form and the post page show a Leaflet map (OpenStreetMap tiles). The author picks an exact pin or an area of 1 to 50 km. Other people see the pin, or only the circle. The home page is still the card grid. The place name is still required to publish. ADR 014.
- There is still no screen to appoint another admin. The demo account is the one with the `admins` row.
- The database is not backed up on a schedule. The deployed site is HTTPS because Render terminates TLS. The free Render database expires; see `docs/adr/007-deploy.md`.

## Folder layout

```
Dockerfile              image build
docker-compose.yml      how "docker compose up" starts the app
render.yaml             Render web service + Postgres (ADR 007)
README.md               how to run it locally, and the live URL
backend/
  requirements.txt      Python packages, with versions
  pytest.ini            so pytest can import the app
  app/
    main.py             creates the FastAPI app, starts the database, serves the page
    database.py         SQLite or Postgres, from DATABASE_URL
    models.py           the tables
    schemas.py          the JSON shapes (what /docs shows)
    auth.py             password hash and the login token
    email_verify.py     the one-time link, the 24h expiry, and who counts as verified
    mail.py             SMTP, or the log line when SMTP_HOST is unset
    constants.py        starter categories and tags
    vocabulary.py       official list, proposals, name cleanup
    seed.py             sample users and crafts, and the demo admin
    routers/            the actual endpoints, split by topic
  tests/                API tests
frontend/
  index.html            the page structure
  styles.css            the mockup look
  app.js                calls the API
docs/                   requirements, this guide, and the ADR notes
```

`backend/data/` appears when you run without Docker. It is gitignored. Don't commit the `.db` file.

## The endpoints

Interactive docs, with a "Try it out" button on each route: http://127.0.0.1:8000/docs

The raw list is http://127.0.0.1:8000/openapi.json

### Open to everyone

| Method | Path | What it does |
|---|---|---|
| GET | `/health` | `{ "status": "ok" }` if the process is up. Docker's healthcheck uses this. |
| GET | `/api/counter` | The current counter value. Starts at 0. |
| POST | `/api/counter` | Adds 1 and returns the new value. |
| POST | `/api/visits` | One page view. Body: `{ "path": "browse" }`. A name that is not on the short list is stored as `page`. No login. No IP address is saved. |
| POST | `/api/auth/register` | Creates an unverified user and sends a one-time link (or logs it when `SMTP_HOST` is unset). Body: `email`, `password` (at least 6 characters), `display_name`. The response is `email` and `message`. It does not include a token. A duplicate email is 409. |
| POST | `/api/auth/login` | Checks the password and returns a token. Body: `email`, `password`. Wrong password is 401 with a vague message, so you can't tell whether the email exists. An unverified account is 403. |
| POST | `/api/auth/resend-verification` | Body: `email`. Sends a new link for an account that is still waiting. At most once a minute (429). A missing account is 404. An account that is already verified is 400. |
| GET | `/verify-email?token=...` | Opens the link from the email. A valid link marks the account verified and shows a short page with a link to log in. An expired or already-used link explains what happened. |

### Need a login token

In `/docs`, click **Authorize** and paste the token from login (without the word Bearer; Swagger adds that). The page does this by itself after you log in.

| Method | Path | What it does |
|---|---|---|
| GET | `/api/auth/me` | The logged-in user, including their own email and `is_admin`. |
| POST | `/api/auth/logout` | Deletes the session. The token stops working. |
| GET | `/api/categories` | Official categories. Pending proposals are not included. |
| GET | `/api/category-fields` | Dropdowns for Textiles, Pottery, Carving, Jewelry, Painting, Embroidery, and Metalwork. Each list ends with Other. The form shows only the picked category. |
| GET | `/api/tags` | Official tags. Pending proposals are not included. |
| GET | `/api/crafts` | Published posts, newest first. Drafts are not in this list. |
| GET | `/api/crafts?q=wool` | Search published posts (title, description, location, backstory, category, tags, author name). A draft never matches, including when you also pass `mine=true`. |
| GET | `/api/crafts?category=Pottery` | Published posts in that category. Unknown names are a 400. |
| GET | `/api/crafts?tag=silver` | Published posts that include that tag. |
| GET | `/api/crafts?mine=true` | My published posts and my drafts. |
| GET | `/api/crafts?mine=true&status=published` | Only my published posts. This is what **My posts** calls. |
| GET | `/api/crafts?mine=true&status=draft` | Only my drafts. This is what **My drafts** calls. Another user gets an empty list. |
| GET | `/api/crafts?mine=true&status=draft&q=bowl` | My drafts narrowed by the same search. Still only mine. |
| GET | `/api/crafts?favorites=true` | Published posts I have favorited. |
| GET | `/api/crafts/{id}` | One post. A draft that isn't mine is a 404. |
| POST | `/api/crafts` | Create a post. `status` is `published` or `draft`. A draft only needs a title. |
| PUT | `/api/crafts/{id}` | Replace my post with a new copy of the fields. This is how a draft becomes published. If the required fields are missing, the response is 422 and the saved draft is left as it was. |
| DELETE | `/api/crafts/{id}` | Delete my post, and its photos, favorites, reports, stories and comments. |
| POST | `/api/crafts/{id}/images` | Upload one photo (jpeg, png, or webp, at most 2 MB). A published post needs at least one. At most seven. |
| GET | `/api/crafts/{id}/images/{image_id}` | The photo bytes. |
| PUT | `/api/crafts/{id}/images/order` | Reorder photos. The first one is the cover. |
| DELETE | `/api/crafts/{id}/images/{image_id}` | Delete one photo. The author, or an admin. |
| POST | `/api/crafts/{id}/favorite` | Favorite, or un-favorite if it was already on. |
| POST | `/api/crafts/{id}/reports` | Body: `reason`, `details`. Both are required. One open report per person per post. A second one is 409. Only a published post can be reported. |
| GET | `/api/crafts/{id}/stories` | Stories on a published post, newest first. A story is the writer's own experience. It is not the backstory. |
| POST | `/api/crafts/{id}/stories` | Body: `body` (1–2000 characters, blank text rejected). Any logged-in user, including the author. Does not change the craft's backstory. |
| DELETE | `/api/crafts/{id}/stories/{story_id}` | The writer, or an admin. Someone else's story is 403. |
| GET | `/api/crafts/{id}/comments` | Comments on a published post, newest first. A separate list from stories. No replies. |
| POST | `/api/crafts/{id}/comments` | Body: `body` (1–1000 characters, blank text rejected). Any logged-in user, including the author. |
| DELETE | `/api/crafts/{id}/comments/{comment_id}` | The writer, or an admin. Someone else's comment is 403. |
| GET | `/api/reports` | Open reports I have sent. Not the admin inbox. |
| GET | `/api/admin/reports` | Admin only. Open reports, newest first. Anyone else gets 403. |
| POST | `/api/admin/reports/{id}/dismiss` | Admin only. Deletes that report and leaves the post published. |
| POST | `/api/admin/reports/{id}/hide` | Admin only. Sets the post's status to `hidden` and deletes every open report on it. The post leaves the feed. |
| GET | `/api/admin/hidden` | Admin only. Posts that are currently hidden. |
| POST | `/api/admin/crafts/{id}/restore` | Admin only. Sets a hidden post back to `published`. |
| DELETE | `/api/admin/crafts/{id}` | Admin only. Deletes any post, plus its photos, favorites, reports, stories and comments. |
| GET | `/api/admin/analytics` | Admin only. Visits, new users, and new published posts. Each is a total, the last 7 days, and the last 30 days. `days` is one count per UTC date for those 30 dates, including zeros. Anyone else gets 403. |
| GET | `/api/proposals` | My proposals. An admin sees everyone's. `?status=pending` is the review queue. |
| POST | `/api/proposals` | Body: `kind` (`tag` or `category`) and `name`. A normal user creates a pending row. An admin adds the name to the official list. A name that is already official is 409. |
| POST | `/api/proposals/{id}/approve` | Admin only. The name becomes official and can be picked on a post. Anyone else gets 403. |
| POST | `/api/proposals/{id}/reject` | Admin only. A pending name stays off the list. Rejecting an official name is 400, because posts already store that text. |

Publishing without a location (or without the other required fields) is a 422, and `detail` is a list of sentences. A draft can omit them. Search, category and tag never return a draft unless the request is the author's draft list (`mine=true` and `status=draft`).

A pending tag or category is not official, so it cannot be saved on a post and it cannot be used as a filter. After approve, `GET /api/tags` or `GET /api/categories` includes it, and the form's chips reload from those routes.

A hidden post is a craft whose `status` is `hidden`. That is the same column a draft uses. It is not a new column. The post is left out of Browse, Search, Favorites, and the author's own list. Opening it by id is a 404 unless the caller is an admin. ADR 009 explains why the report itself has no status column: an open report is a row, and resolving it deletes the row. Pull request #22 added this. The milestone report notes that the live site still has to deploy it.

Stories and comments are only on a published post. A draft returns 400. They are two tables, not columns on `crafts`, so `create_all` creates them on the deployed database. A story does not change `backstory`. There is no parent id, so there are no replies. Both lists are newest first. ADR 012.

Parts of a craft are optional. They travel on the craft body as `parts`: a name, a material, a color, and a short detail. A save replaces the whole list. `[]` means one piece, and that craft still publishes. The rows are `craft_parts`, not a new column. ADR 015.

`category_fields` on a craft is optional. It is an object of answers for the category, for example `{"fiber": "Wool"}`. A value that is not one of the dropdown options is the short text from Other, up to 80 characters. The word `Other` on its own is not stored. A key that does not belong to that category is a 422. Leaving the object out does not block publishing. The response lists the filled answers with their labels, and the post page shows them. The rows are in `craft_category_fields`. ADR 016.

## How a request gets to the database

Example: I am logged in and I click **Publish** on a new kilim.

1. `app.js` reads the form and sends `POST /api/crafts` with a JSON body. The header is `Authorization: Bearer <token from localStorage>`.
2. Uvicorn, which is the Python web server, hands the request to FastAPI.
3. FastAPI matches the path to `create_craft` in `backend/app/routers/crafts.py`. It parses the JSON into a `CraftIn` object (`schemas.py`). If the types are wrong (a latitude of 999, a weird image URL), it stops here with 422.
4. `get_current_user` in `auth.py` reads the token, loads the row in `sessions`, checks it hasn't expired, and loads the user. If that fails, the route never runs and the response is 401.
5. `check_rules` makes sure a published post has a location, a real category, and so on.
6. The route builds a `Craft` row, `db.add` + `db.commit` writes it to SQLite, and the response JSON goes back. The new id is in that JSON.
7. The page shows the toast "Your craft is published!" and calls `GET /api/crafts` again, so the new card is at the top of the grid.

Saving a draft is the same path with `"status": "draft"`. `check_rules` then only requires a title (and a real category or tag, if you sent one). The row is written with status draft. `GET /api/crafts` leaves it out, including when `q` is set. `GET /api/crafts?mine=true&status=draft` returns it to the author. Publishing later is a PUT of that same id. The check runs before the write, so a 422 does not change the draft.

The counter is the same path with fewer steps. `POST /api/counter` doesn't look at the token. It loads row 1 of the `counter` table, adds one, commits, and returns the number. There is no button for it on the page. Try GET and POST from `/docs`.

The database is opened in `database.py`. The URL comes from the environment variable `DATABASE_URL`. If it isn't set, the file is `backend/data/crafts.db` (SQLite). Docker Compose points it at a SQLite file on a volume. Render points it at Postgres; `postgres://` and `postgresql://` are rewritten so SQLAlchemy uses the psycopg driver. Tables are created on startup if they don't exist (`create_all`). Nothing here migrates old tables; if I change a column during development I delete the file (or the Render database) and let it recreate. That is fine while the data is sample data. Drafts did not need that: a draft is the existing `status` column set to `draft`.

`seed.py` runs on startup only when the users table is empty. Restarting does not duplicate the sample crafts. Hiding a reported post did not need a new column either: it sets the existing `status` to `hidden`. The `reports` table was already created by the prototype, so resolving a report deletes the row instead of setting a status that `create_all` would not add. ADR 009 is the longer version.

## What the Docker files do

`Dockerfile`

- Starts from the small official Python 3.12 image.
- Copies `requirements.txt` and installs it.
- Copies the backend and the frontend into `/app`.
- Sets `PYTHONPATH` so `import app` works, and points `DATABASE_URL` at `/data/crafts.db`. Render overrides that URL.
- Runs `uvicorn app.main:app` on `0.0.0.0` and on `$PORT` (8000 when `PORT` is unset) so it is reachable from outside the container.

`docker-compose.yml`

- Builds that image as the service `web`.
- Publishes port 8000.
- Mounts a volume called `craft-data` at `/data`, which is where the database file sits.
- Checks `/health` every few seconds so you can see whether the container is actually serving.

`docker compose up --build` is the whole start sequence. The first time, the image builds and the sample crafts are inserted. After that, new posts stay in the volume.

## Tests

From the repo root, inside Docker:

```bash
docker compose run --rm --build web pytest -v
```

Or from `backend/`, with the dependencies installed:

```bash
pytest -v
```

`tests/conftest.py` points `DATABASE_URL` at a temporary file for each test and starts the app with FastAPI's TestClient, so the tests hit the real routes. They cover health, the counter, the docs page, login, the seeded feed, creating a post, the location rule, drafts (save an unfinished one, hide it from the feed and from search, edit it, reject a publish that is still incomplete, then publish it), edit/delete permissions, search, favorites, reports (file one, refuse a duplicate, admin list, dismiss, hide, restore, delete, and the 403), logout, and tag approval (propose, the 403 for a non-admin, approve, reject). `tests/test_drafts.py` is the draft file. `tests/test_tag_approval.py` is the tag file. `tests/test_reports.py` is the report file. `tests/test_stories_comments.py` is stories and comments (create, list newest first, delete your own, refuse someone else's, admin delete, anonymous 401, empty text 422). `tests/test_location.py` is the pin, the radius, and who can see an exact point. The draft file also calls `check_rules` directly, which is the same check the routes use. On 6 December 2026 `pytest -v` in `backend/` was 113 passed and 1 warning. The same count came from `docker compose run --rm --build web pytest -v`. The transcript is `docs/test-results.txt`.

## Demo account

`atakan@example.com` / `password`

That user owns the "Hand-woven Yörük kilim" sample post, and that user is the admin for tag and category proposals and for reports. Startup writes a row in `admins` for this email every time, including when the sample crafts are not inserted again. The other names on the cards are sample authors. I generated passwords for them and did not write them down, so they can't be used to log in.

To try a proposal: register a second account, open **New Craft**, type a tag under the official chips, and click **Propose**. It will not appear in the chips. Log out, log in as `atakan@example.com`, open **Proposals** in the account menu, and click **Approve**. The tag can then be picked on a post.

To try a report: while logged in as the second account, open a published post, click **Report**, and send a short reason. Log in as `atakan@example.com` and open **Reports**. **Dismiss** leaves the post up. **Hide post** removes it from the feed until **Restore**.

`DEMO_EMAIL` and `DEMO_PASSWORD` replace that login the first time the sample data is inserted. They do not change a database that already has users. The deployed site sets them in `render.yaml` to the same public values.
