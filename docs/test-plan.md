# Test plan and results

The automated tests are pytest, against the real routes, on a temporary SQLite file. They do not touch `backend/data/crafts.db` or the Docker volume. There are no browser tests. The user-test section is a manual script for the live site.

## How to run the unit tests

With Docker, from the repo root. This is the command that does not depend on a local Python install:

```bash
docker compose run --rm --build web pytest -v
```

`--build` picks up code changes. `--rm` removes the test container afterwards. Inside the image, pytest runs in `/app/backend`.

Without Docker, from `backend/`, with the virtualenv activated:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -v
```

Python 3.12, and the packages pinned in `backend/requirements.txt`. The same system requirements as the README (Git, and either Docker or Python).

## Result of the run on 6 December 2026

I ran `pytest -v` in `backend/` on 6 December 2026, after `GET /api/counter` and `POST /api/counter` were removed. **112 passed**, and there was 1 warning. The warning comes from Starlette's test client importing `httpx`. It is not a failed test.

The transcript is `docs/test-results.txt`. The paths in that file are the machine I ran it on. The pass/fail lines are the result.

The same day I ran `docker compose run --rm --build web pytest -v` from the repo root. That was also 112 passed, with the same warning.

An earlier run, on 30 November 2026 against commit `46f2bbf` (report review, pull request #22), was 39 passed. The suite has grown since then.

The tests do not start Postgres. `test_render_postgres_url_names_the_driver` only checks that a Render-style URL is rewritten to the psycopg driver. The live site is the place the Postgres path actually runs.

## What the unit tests cover

`backend/tests/test_api.py` is the main flow: health, the `/docs` page, the homepage, login required for crafts, the seeded feed, a wrong password, register and a duplicate email, creating a post, the location and official-tag rules, a private draft, edit and delete permissions, search and filters, favorite and report, logout, and the rule that `status=draft` on the public feed is rejected.

`backend/tests/test_drafts.py` is the draft story in more detail: a title is enough, an unfinished publish is rejected and the draft stays, the author can edit and then publish, search can narrow the author's own draft list, and the author can delete a draft.

`backend/tests/test_reports.py` is the report queue. A person can report a published post once. A second report on the same post is 409. An admin can list open reports and dismiss one. An admin can hide the post, restore it, and delete it. Someone who is not an admin gets 403 on the admin routes, and a missing token gets 401.

`backend/tests/test_category_fields.py` is the optional per-category answers (issue #29). Publishing still works when they are left empty. A textile answer is stored and returned with its label. Other stores the typed text. A bare Other is dropped. An unknown key, a value over 80 characters, and a key for the wrong category are 422. Switching category replaces the rows. A rejected publish leaves the saved answers. Metalwork works once an admin adds that category. Deleting the post removes the rows. The rows are the `craft_category_fields` table, not new columns on `crafts`.

`backend/tests/test_stories_comments.py` is stories and comments on a published post (issue #28). A logged-in user, including the author, can add either. The list is newest first and shows the author name and the date. The writer can delete their own. Someone else gets 403. An admin can delete any. A missing token is 401. Empty or blank text is 422. A draft is 400. The craft's backstory is unchanged. Deleting the post removes both lists.

`backend/tests/test_tag_approval.py` is the vocabulary story: picking from the official list, the demo account is the admin, a proposal stays pending, a non-admin gets 403, reject, an admin adds a name directly, bad or duplicate names, proposals are private unless you are the admin, and startup still fills the lists and the admin row when users already exist.

`backend/tests/test_settings.py` is the environment: SQLite URLs stay as they are, a Postgres URL gets the driver name, a missing `DATABASE_URL` means the SQLite file, and `DEMO_EMAIL` / `DEMO_PASSWORD` can replace the test login on a fresh database.

`backend/tests/test_email.py` is email verification (FR-30). Register does not return a token, and login is 403 until the link is opened. The link works once. An expired token and an unknown token are refused. Resend is 429 inside a minute, then a new token replaces the old one. The seeded account, and a user inserted with no `email_verifications` row, can still log in. The SMTP password is not in the log. Other tests call `register` in `test_api.py`, which opens the link before it logs in.

`backend/tests/test_colors.py` is the colors text (FR-31). A value such as `clay #c2755a` is stored as that string. Search finds it by the name and by the hex. The seeded kilim is still `Madder red, indigo, natural`, and a search for madder finds that post. A draft is not in the public search. Publishing with colors empty is still 422, and that draft is left unchanged. The wheel is `frontend/colors.js`. Pytest does not click it.

## What they do not cover, and why

I kept the tests on the API. There is no browser runner, so these are not checked by pytest:

- The preview button. It only opens the popup with what is typed (`frontend/app.js`).
- The color wheel on the craft form. `test_colors.py` checks the stored string and search. It does not drag the canvas wheel. A color is added only by the Add button in that popup.
- Layout on a phone. The CSS has two breakpoints. I have not written a test for that, and I have not recorded a phone pass in the user tests below.
- Accessibility beyond what happens to be in the HTML (labels, some alt text).
- Image resizing and password-reset email. Those are not built, so there is nothing to pass. Email verification is covered by `test_email.py`. Report review is covered by `test_reports.py`. Admin traffic numbers are covered by `test_analytics.py`. The map rules (pin, radius, who sees an exact point) are in `test_location.py`. Pytest does not open a browser, so the Leaflet page itself is not in that run. The login card is checked only as HTML: the demo account and the old "forgot password" note are not in the page.
- That a stored password is the hash and not the plain text. Login rejects a wrong password, and the register response does not contain `password_hash`. The hash function itself is in `backend/app/auth.py` and described in ADR 003.
- A second click through Postgres. `test_render_postgres_url_names_the_driver` only checks that a Render-style URL is rewritten. The tests themselves use SQLite. The live site is the Postgres run. See below.

## Deployment check on 30 November 2026

I called the live site, <https://indigenous-crafts-69l9.onrender.com>. This was HTTP, not a click through the pages.

- `GET /health` returned `{"status":"ok"}`.
- `POST /api/auth/login` with `atakan@example.com` / `password` returned 200. The user was Atakan İ., and `is_admin` was true.
- `GET /api/crafts` returned 16 published posts. The first title was "Hand-woven Yörük kilim". The craft JSON had no `email` field.
- `GET /api/categories` returned the six starter categories. `GET /api/tags` included wool, natural-dye, clay, wood, beads, and silver.
- `GET /api/proposals?status=pending` returned 200 and an empty list.
- `GET /api/crafts?status=draft` returned 400, with the message that status is only for your own posts (`mine=true`).
- The HTML of the homepage includes My drafts, Proposals, Save as Draft, Preview, and the report dialog.

The OpenAPI document on that host, checked again just after pull request #22 merged, still matched the earlier `main`: proposals and drafts were there, and `/api/admin/reports` was not. That was right after the merge.

On 6 December 2026 I fetched the live `/openapi.json` again. It lists the same paths as this repo, including the admin report routes, analytics, photos, stories, comments, category fields, `POST /api/auth/resend-verification`, and `GET /verify-email`. None of those operations is marked deprecated.

## User tests

Do these on the live site before the demo. Use a normal browser. The Result column is empty on purpose: I checked the API, and I did not click through this script, so I am not filling in passes I did not see.

Test login: `atakan@example.com` / `password`. That account is the admin. For the proposal step, register a second account (any email you control, password at least 6 characters) and open the verification link before you log in. Until that link is opened, login is refused. The seeded demo account can still log in.

The story: someone looks up a kilim, saves an unfinished post, finishes it, a second person suggests a tag, and that second person reports a post the admin then hides or dismisses.

| # | Steps | What I expect | Result |
|---|---|---|---|
| 1 | Open the site in a private window, logged out. | A login card. The feed of crafts is not on the page. | _(fill in)_ |
| 2 | Log in as `atakan@example.com` / `password`. | The masonry feed. "Hand-woven Yörük kilim" is among the cards. | _(fill in)_ |
| 3 | Open that kilim. | Title, description, backstory, tags, and the location text. The picture area is the grey placeholder. The location is a map with a pin (this sample post already had coordinates). | _(fill in)_ |
| 4 | Search for `wool`. | Published textile posts. A draft, if you already made one, does not show up here. | _(fill in)_ |
| 5 | Favorite the kilim, open Favorites, then favorite it again. | It appears under Favorites, then leaves that list. | _(fill in)_ |
| 6 | + New Craft. Type only a title, for example "Child's woven belt". Save as Draft. | It is under My drafts. Browse does not show it. | _(fill in)_ |
| 7 | Open that draft, Edit, fill the required fields (description, category Textiles, tag wool, height and width or a diameter, a unit, colors, tools, backstory, location, and at least one photo). Publish. | It leaves My drafts and shows up in the feed. Depth can stay empty. | _(fill in)_ |
| 8 | Try to publish a new post with the location left empty. | The form rejects it. The post is not in the feed. | _(fill in)_ |
| 9 | Log out. Register a second account, open the verification link, log in, and from New Craft propose a tag such as `copper`. | It does not appear as a chip you can pick. Login before the link is opened is refused. | _(fill in)_ |
| 10 | Log out, log in as the demo account, open Proposals, Approve that tag. | The tag can be picked on a new post. | _(fill in)_ |
| 11 | As the second account, open a published post, click Report, pick a reason, write a sentence, submit. Try to report that same post again. | The first report submits. The second is refused while the first is still open. | _(fill in)_ |
| 12 | Log in as the demo account and open Reports in the account menu. | The report is in the open list, with the post title and the reporter's name. There is no email address. | _(fill in)_ |
| 13 | Dismiss that report. Report the post again as the second account, then as the admin choose Hide post. | Dismiss leaves the post in the feed. Hide takes it out of Browse and Search. It shows under Hidden posts. | _(fill in)_ |
| 14 | Restore the hidden post, then (on a post you can afford to lose, or after hiding again) Delete. | Restore puts it back in the feed. Delete removes it. | _(fill in)_ |
| 15 | Log out. | The feed is gone. The login card is back. | _(fill in)_ |
| 16 | Narrow the window to a phone width, or open it on a phone. | The grid goes to one column and the form stacks. Note anything that overflows. | _(fill in)_ |

If a step fails, write what you saw in Result. Steps 12 to 14 use the admin report routes, which are on the live `/docs` page. Traffic is in the account menu for the demo account. The map is on the form and the post page: a pin, or an area of 1 to 50 km. On an area, another account should see the circle and not a pin. The home page stays the card grid. A new account has to open the verification link before login. The seeded demo account does not.
