Live site: <https://indigenous-crafts-69l9.onrender.com>

API docs (Swagger): <https://indigenous-crafts-69l9.onrender.com/docs>

Test login: `atakan@example.com` / `password`. That account is the admin, so it can approve a tag or category proposal.

This repo is the assignment for the class with the code SWE573 (Software Development Practice).

The site is a working version of the Indigenous Crafts & Arts website. People log in, browse a masonry feed of crafts, open a post, publish a new one, or save a draft and publish it later. They can propose a tag or category, and the demo account can approve it. There is a FastAPI backend, a database (SQLite on your machine, Postgres on the deployed site), and a plain HTML page that calls the API.

A new account has to open a verification link before it can log in. Accounts that were already in the database, including the test login, can still log in. The demo admin can open **Traffic** for visit, new-user, and new-post counts. The form and the post page show a real map (Leaflet, OpenStreetMap). The author can set an exact pin or an area of 1 to 50 km. Other people see the pin, or only the circle. The home page is still the card grid. Publishing needs at least one photo. People can report a published post, and the demo account can dismiss the report or hide the post. A published post also has stories and comments. `docs/prototype-guide.md` explains what is here and what is not, and `docs/adr/` is where I wrote down why I picked this stack.

The public site is deployed on Render, at the address above. Local Docker Compose still uses SQLite. Why the deployed database is Postgres is in `docs/adr/007-deploy.md`.

## System requirements

I followed the commands below on Ubuntu 24.04 (kernel 6.12) on 6 December 2026.

- Git
- Docker Engine and Docker Compose v2. The command is `docker compose`, with a space. I used Docker Engine 29.1.3 and Compose 2.40.3. The Docker daemon has to be running before `docker compose up`. On that Ubuntu machine Compose printed a warning that buildx is not installed. The image still built, and `http://127.0.0.1:8000/health` returned `{"status":"ok"}`.
- A web browser
- Port 8000 free. Compose publishes `8000`, and the local server listens on `8000`.

To run it without Docker: Python 3.12 and `pip`. I used Python 3.12.3. The packages are pinned in `backend/requirements.txt`. On Ubuntu, `python3 -m venv` needs the `python3.12-venv` package. The Docker image is `python:3.12-slim`, so the container does not use the Python installed on the host.

The shell snippets are bash. They are the same on macOS when Docker Desktop is installed and `python3` is 3.12. On Windows, use WSL so `source .venv/bin/activate` works.

## Run it with Docker

From the repo root:

```bash
docker compose up --build
```

The first time, Docker downloads the Python image and installs the packages. Later starts are quicker.

Then open:

- the site: http://127.0.0.1:8000
- the API docs (Swagger): http://127.0.0.1:8000/docs

The test account is `atakan@example.com` / `password`. That account is the admin, so it can approve a tag or category proposal and review reports. The feed is already filled with sample crafts. There is no counter button on the page. `GET /api/counter` and `POST /api/counter` are still in the API. Try them from the `/docs` page without logging in. They are not the Traffic numbers.

Stop it with Ctrl+C. The database file lives in a Docker volume named `craft-data`, so the posts are still there the next time you start.

`docker compose down` stops the container and keeps the volume. `docker compose down -v` deletes the volume too. The next start loads the sample crafts again.

## Run it without Docker

From the repo root:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Same URLs as above. The SQLite file is created at `backend/data/crafts.db` (gitignored). Delete that file if you want the sample crafts to be loaded again from scratch.

## Environment variables

None of these are required on your own machine. The defaults are what `docker compose up` and the local `uvicorn` command use. On Render, `render.yaml` sets them. Do not commit a `.env` file, and do not commit a real database password.

| Variable | Required? | Default | What it does |
|---|---|---|---|
| `PORT` | Set by Render | `8000` | The port uvicorn listens on. Render sends traffic to this port (their default is `10000`). Compose publishes `8000`. |
| `DATABASE_URL` | On Render, yes | SQLite file `backend/data/crafts.db` | SQLAlchemy URL. Compose sets `sqlite:////data/crafts.db`. Render sets a Postgres URL from the database in `render.yaml`. `postgres://` and `postgresql://` are rewritten to `postgresql+psycopg://` in `database.py`. |
| `SEED_DEMO_DATA` | No | `1` | `1` loads the sample users and crafts when the users table is empty. `0` skips that. Restarting does not insert them again. |
| `DEMO_EMAIL` | No | `atakan@example.com` | Test account email, used when the sample data is first inserted. That account is the admin. Every startup adds an `admins` row for it if the user exists, even when the crafts are not inserted again. |
| `DEMO_PASSWORD` | No | `password` | Test account password. This is a public class login, also written in `render.yaml`. It is not a private secret. If you pick a different one, set it in the environment of the machine that runs the app. Do not commit it. Changing it after the first boot does nothing, because the seed skips a database that already has users. |
| `SMTP_HOST` | On Render, if you want real email | empty | SMTP server. If this is empty, the app does not send mail. It writes the verification link to the log instead, which is enough for a laptop and for the tests. |
| `SMTP_PORT` | No | `587` | SMTP port. The app uses STARTTLS on this port. |
| `SMTP_USER` | With `SMTP_HOST` | empty | SMTP username. For Gmail this is the Gmail address. For Brevo it is the SMTP login from the Brevo dashboard. |
| `SMTP_PASSWORD` | With `SMTP_HOST` | empty | SMTP password. A Gmail app password, or a Brevo SMTP key. Not your normal mailbox password. Do not commit it. The app never writes it to the log. |
| `SMTP_FROM` | With `SMTP_HOST` | falls back to `SMTP_USER` | The From address on the verification email. Brevo only delivers from a sender you have verified there. |
| `APP_BASE_URL` | On Render, yes | `http://127.0.0.1:8000` | The site address with no path on the end. The link in the email is `{APP_BASE_URL}/verify-email?token=...`. On Render set this to `https://indigenous-crafts-69l9.onrender.com`. |

`PORT` is read by the process command in the `Dockerfile`, not by Python. The others are read when the app starts.

A copy of the mail variables is in `.env.example`. Copy it to `.env` (that file is gitignored) and fill it in if you want real email locally. Docker Compose reads `.env` for the values that `docker-compose.yml` names, which are `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, and `APP_BASE_URL`. It does not pass `DEMO_EMAIL` or `DEMO_PASSWORD` into the container, so Compose uses the defaults in the table. Exporting `DEMO_EMAIL` and `DEMO_PASSWORD` does change a local `uvicorn` process. Without Docker, export the mail variables in the shell before `uvicorn`, or run `set -a; source .env; set +a`. A Gmail app password works (`SMTP_HOST=smtp.gmail.com`, port 587, `SMTP_USER` and `SMTP_FROM` set to that Gmail address). A free Brevo SMTP sender works too (`SMTP_HOST=smtp-relay.brevo.com`, port 587, the Brevo SMTP login and key, and a From address Brevo has verified). If `SMTP_HOST` is left empty, register still works: the link is in the process log.

## Tests

The tests use a temporary SQLite file. They do not touch `crafts.db` or the Docker volume. What they cover, the manual checks for the live site, and the last result (113 passed, 1 warning, on 6 December 2026) are in `docs/test-plan.md`. The pytest transcript is `docs/test-results.txt`.

With Docker, from the repo root (this is the command to trust):

```bash
docker compose run --rm --build web pytest -v
```

`--build` picks up code changes. `--rm` deletes the test container afterwards. Pytest's working directory inside the image is `/app/backend`.

Without Docker, from `backend/` with the virtualenv activated:

```bash
pytest -v
```

## Try a draft

Log in as `atakan@example.com` / `password`.

1. Click **+ New Craft**, type a title, leave the other fields empty, and click **Save as Draft**.
2. Open **My drafts** in the header, or under your name. The post is there. **Browse** and **Search** do not show it. A second account does not see it either.
3. Open the draft and click **Edit**. Fill in the required fields (description, category, at least one tag, height and width or a diameter, a unit, colors, tools, backstory, location, and at least one photo) and click **Publish**. Depth can stay empty. Pattern and a YouTube link are optional.
4. It leaves **My drafts** and shows up at the top of the feed. The first photo is the cover on the card. The post shows the rest. Hover a photo to magnify it.

Publishing with one of those fields still empty is rejected, and the draft stays private. A draft can be saved with no photo. A photo link is optional and is only shown when the post has no uploaded photo.

## Try parts

On **+ New Craft**, under **Size, pattern, and video**, the **Parts** section is optional.

1. Click **Add a part**. Type a name, a material, a color, and a short detail. **Add a part** again for a second piece. **Remove** drops one.
2. Leave the section empty when the craft is a single piece. It still publishes.
3. Open the published post. The parts are listed under **Tools**, in the order you added them.

## Try a report

1. Log in as anyone except the demo account (register a second user). Open a published post and click **Report**. Write a short reason and submit. A second report on the same post is refused while the first one is still open.
2. Log out, log in as `atakan@example.com` / `password`, and open **Reports** in the account menu.
3. **Dismiss** drops the report and leaves the post in the feed. **Hide post** takes it out of the feed. It then shows under **Hidden posts**, where **Restore** publishes it again and **Delete** removes it.

The same calls are under **admin** in `/docs`. The routes are `POST /api/crafts/{id}/reports`, `GET /api/reports`, `GET /api/admin/reports`, `POST /api/admin/reports/{id}/dismiss`, `POST /api/admin/reports/{id}/hide`, `GET /api/admin/hidden`, `POST /api/admin/crafts/{id}/restore`, and `DELETE /api/admin/crafts/{id}`. Those routes are on the live `/docs` page.

## Try a story and a comment

Log in, open a published post (not a draft). Under the post there are two lists, **Stories** and **Comments**. Newest first.

1. Write a story about your own experience with that craft, or a similar one, and click **Add story**. Your name and the date show on it. The **Backstory** above does not change.
2. Write a shorter note and click **Add comment**. It stays in the comments list. It is not nested under the story.
3. **Delete** removes your own entry. It does not remove someone else's, unless you are logged in as the admin (`atakan@example.com`).
4. A blank box is refused. A draft has neither list.

The same calls are under **stories and comments** in `/docs`: `GET` and `POST /api/crafts/{id}/stories`, `DELETE /api/crafts/{id}/stories/{story_id}`, and the matching `/comments` routes.

In Swagger at `/docs`, the same steps are the craft routes. Click **Authorize** and paste the token from `POST /api/auth/login` (Swagger adds the word Bearer). Then:

- `POST /api/crafts` with `"status": "draft"` and a title. The other fields can be empty strings.
- `GET /api/crafts?mine=true&status=draft` lists that draft. `GET /api/crafts?q=` with the same title does not.
- `PUT /api/crafts/{id}` with `"status": "published"` and the full body publishes it. A body that is still missing a required field is a 422, and the draft is unchanged.

## Try the traffic page

Log in as `atakan@example.com` / `password`. Open the account menu and click **Traffic**.

The table shows visits, new users, and new published posts. Each row has a total, the last 7 days, and the last 30 days. Above the table, three lines show the same counts for each of the last 30 UTC days, including days that are zero. Opening Browse, a post, or this page writes one visit. A second account does not see **Traffic**. Calling `GET /api/admin/analytics` without the admin token is 401 with no token and 403 for a normal account.

In Swagger at `/docs`, the same routes are under **analytics**: `POST /api/visits` (no login) and `GET /api/admin/analytics` (Authorize with the admin token). The counter routes are a separate demo. They are not these numbers. There is no counter button on the page.

## Where to read next

- `docs/prototype-guide.md` — folder layout, every endpoint, and how a click gets to the database
- `docs/design.md` — components and the data model for this milestone. The diagrams are linked from that file
- `docs/adr/` — short decision notes, ADR 001 through ADR 018 (the last two are email verification and the color picker)
- `docs/requirements.md`, `docs/userstories.md`, `docs/stakeholders.md` — the course documents this site is aiming at
- `docs/test-plan.md` and `docs/test-results.txt` — how the tests are run, and the last verbose pytest output
- `docs/api-examples.md` — three real request/response examples
- `reports/m2_ileri.md` — the Milestone 2 report
- `AI_USAGE.md` — where a coding tool was used after Milestone 1
