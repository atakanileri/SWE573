# AI usage

This file is the record of AI coding tools used after Milestone 1. Milestone 1 is the requirements work: stakeholders, user stories, and the SRS, committed under the GitHub account `atakanileri` in September and October 2026. Those commits are not listed here. I am not claiming a tool wrote them.

After that, the implementation was written with Cursor's coding agent. In git those commits are authored `Cursor Agent <cursoragent@cursor.com>`. I reviewed them by reading the routes against the ADRs and by keeping the pytest suite green before merging. The design choices are written in `docs/adr/`, so the reason is in the repo and not only in a chat.

The account `ahesteinternal` is the account the AI coding tool ran under and appears as co-author on commit 35a5927. Git history was intentionally not rewritten.

Later tool commits are co-authored by `atakanileri`, not by `ahesteinternal`. I left that as it is as well.

## First running prototype

- Tool: Cursor coding agent.
- Task: the first running prototype. FastAPI, SQLite, the HTML page, Docker Compose, API tests, and the ADR notes. Commit `35a5927` (16 November 2026). Merged in pull request #7.
- Level of reliance: high. The commit is authored by the tool. The co-author trailer is `ahesteinternal`.
- How it was validated and what I changed: the tests in that commit exercise the routes. I merged #7 myself after reading the ADRs (stack, database, auth, the plain page, the API shape, Docker). I did not rewrite the history to put a different author on `35a5927`. Where the tool and the requirements disagree, the ADRs say so in the open, for example the stubbed email check in ADR 003.

## Deploy on Render

- Tool: Cursor coding agent.
- Task: read `PORT`, `DATABASE_URL`, and the test login from the environment; add `render.yaml`; document why the deployed database is Postgres. Commits `9d40763`, `9389272`, `b6ebe78`, merged with the prototype in pull request #7 (23 November 2026). Co-authored by `atakanileri`.
- Level of reliance: high for the code and the ADR. The decision (Postgres on Render, SQLite at home, no Alembic) is the one I am prepared to defend, and it is ADR 007.
- How it was validated and what I changed: `test_settings.py` checks the URL rewriting and the demo login env vars. A JSON search had to cast to `TEXT` because Postgres rejects a cast of JSON to `VARCHAR`. That line is in `backend/app/routers/crafts.py` and landed in `9d40763`. I did not invent a second database password in the repo. Render injects `DATABASE_URL`.

## Drafts

- Tool: Cursor coding agent.
- Task: save a private draft, list it, publish it later, and keep it out of search. Commits `8cc9a46`, `3ae4f52`, `366b76d`, `458c1f0`. Merged in pull request #20 (closes issue #14). Co-authored by `atakanileri`.
- Level of reliance: high for the route changes, the tests, and the page. The design (reuse `crafts.status`, do not add a column) was fixed before the code, because `create_all` does not alter the live table. ADR 005 records that.
- How it was validated and what I changed: `backend/tests/test_drafts.py` and the draft cases in `test_api.py`. I checked the rule I care about: a 422 on publish does not overwrite the saved draft, and another user gets 404. The page gained My drafts. I did not add a drafts table afterwards.

## Tag and category approval

- Tool: Cursor coding agent.
- Task: official tags in the database, proposals, and an admin approve/reject. Commit `ca0c72e`. Merged in pull request #21 (closes issue #15). Co-authored by `atakanileri`. ADR 008.
- Level of reliance: high for the implementation. The shape (new `vocabulary` and `admins` tables, not a column on `users`) is the same `create_all` constraint as the drafts work.
- How it was validated and what I changed: `backend/tests/test_tag_approval.py`, including the 403 for a non-admin and the startup path that still inserts the demo admin when users already exist. I can walk the proposal route in `backend/app/routers/proposals.py`. Rename of an official name was left out on purpose, and the ADR says why.

## Report review

- Tool: Cursor coding agent.
- Task: let a person report a published post, and let the admin dismiss it or hide the post, then restore or delete it. Commit `46f2bbf`, merged in pull request #22. Issue #16. ADR 009. The route file is `backend/app/routers/moderation.py`.
- Level of reliance: high. The commit is authored by Cursor Agent. I did not see an `ahesteinternal` trailer on this commit.
- How it was validated and what I changed: `pytest -v` on that commit, 30 November 2026, 39 passed. The tests are `backend/tests/test_reports.py` (report once, dismiss, hide, restore, delete, 403). Hiding reuses `crafts.status` (`hidden`) and resolving a report deletes the row, for the same `create_all` reason as the drafts and the tags. I also called the routes locally and copied the responses into `docs/api-examples.md`. The work was merged in pull request #22. When I checked the live site just after that, the admin routes were not listed yet.

## Structured dimensions, pattern, and a YouTube link

- Tool: Cursor cloud agent.
- Task: issue #26, FR-27. Replace the free-text dimensions field with height, width, depth, an optional diameter, and a unit dropdown (`cm`, `mm`, `m`, `inch`). Add an optional pattern description and an optional YouTube link. Store the new values in a `craft_details` table. ADR 013. Stories and comments already use FR-24, FR-25, and FR-26, and analytics is ADR 010, so this note is the next number.
- Level of reliance: major generation. The cloud agent wrote the model, the checks, the form, the post page, the tests, and the ADR.
- How it was validated and what I changed: `backend/tests/test_craft_details.py` covers a flat publish with no depth, a diameter-only publish, a rejected unit, a valid and an invalid YouTube link, and a saved pattern. Publishing in those tests saves a draft, uploads one photo, then publishes, because a photo is also required. I review this before I rely on it. I read the publish rule in ADR 013 against the form, and I try one flat kilim, one round piece, a bad unit, and a bad YouTube link on the running site. The old sample posts should still show their text size.

## Admin traffic numbers

- Tool: Cursor cloud agent.
- Task: issue #17, FR-22. An admin-only page with visits, new users, and new published posts (total, last 7 days, last 30 days). A new `visits` table, one row per page view, no IP address. The demo counter is left alone.
- Level of reliance: major generation. The commit is authored by the cloud agent. The route, the page, the tests, and ADR 010 were produced by the tool.
- How it was validated and what I still have to do: I need to review this myself. Read `backend/app/routers/analytics.py` and `docs/adr/010-analytics.md`, run `pytest -v` from `backend/`, and log in as the demo admin to open **Traffic**. A second account must not see the menu item, and `GET /api/admin/analytics` as that account must be 403. I should confirm the numbers match what I just did (a new account, a published post, a draft that does not count). I have not changed the design after the tool wrote it.
- Follow-up, same tool, still major generation: a per-day series on that same response, and an inline SVG of the three lines for the last 30 UTC days. Chart.js was not added. ADR 010 says why the SVG is the graph. I still need to read `drawTrafficChart` in `frontend/app.js` and check that a quiet day sits on zero.

## Craft photos

- Tool: Cursor cloud agent.
- Task: issue #25. Add photos by dragging them onto the form or by picking files. Publishing needs at least one, a post holds at most seven, and each file is jpeg, png, or webp and at most 2 MB. The bytes go in a new `craft_images` table and are served by the API, not written to disk. The first photo is the cover. A round lens follows the cursor on the form preview and on the published post. `image_url` stays as a fallback for an older post. Commits `34ca376` and `a310121`. ADR 011, because ADR 010 is the analytics note.
- Level of reliance: major generation. Those commits are authored by the tool. I review them before merging.
- How it was validated and what I still have to do: the tool ran `pytest` and tried the form in a browser (choose a file, drop a second one, publish, and hover the lens on the preview and on the post). I still have to read `backend/app/images.py`, `backend/app/routers/images.py`, and ADR 011, run pytest myself, and do the same clicks. I merge only after that.

## UI refresh — Weft Museum

- Tool: Cursor cloud agent. The style mockups were made by an AI assistant. I chose option C, Weft Museum, and asked for that look on the pages that were already there.
- Task: issue #30. Restyle browse, the craft form, the post popup, login and register, the proposal and report pages, and the report popup. The look is in `frontend/styles.css` (variables and classes). `frontend/index.html` only gained the Google Fonts link and the small line under the title. `frontend/app.js` only gained a category stripe on the cards and the same stripe on the post popup. No new framework and no build step. Behavior and API calls stay the same. The location and map markup was not restructured, so a map change can merge on top.
- Level of reliance: major generation. The mockups and the restyle were AI-generated.
- How it was validated and what I still have to do: I selected the design. I still need to review the pages myself, including at phone width, and confirm the clicks are unchanged (search, chips, open a post, save a draft, publish, log in, report). Pytest does not look at CSS. I should run it before I merge.

## Map on the post (issue #18)

- Tool: Cursor cloud agent.
- Task: replace the grey grid with a Leaflet map and OpenStreetMap tiles, on the craft form and the post page. The author chooses an exact pin or an area of 1 to 50 km. Other people see the pin, or only the circle. The place name stays required to publish. Existing posts that already have coordinates stay pins. The choice is a new `craft_locations` table. ADR 014, because ADR 010 is analytics, ADR 011 is photos, and ADR 012 is stories and comments.
- Level of reliance: major generation. The cloud agent wrote the model, the routes, the tests, the page, and the ADR.
- How it was validated and what I changed: I review this before merging. I read ADR 014 against the `create_all` limit (a new table, not a new column on `crafts`). I run `pytest -v` from `backend/` and expect the location tests in `backend/tests/test_location.py` to pass with the rest of the suite. Publishing in those tests saves a draft, uploads one photo, then publishes with a size (height and width, plus a unit), because a published post now needs both a photo and a size (FR-27, ADR 013). I log in, open a post that already has coordinates and check the pin, then publish one area and open it as a second account and check that the circle has no pin. The home page stays the card grid. I do not treat the generated code as correct until those checks pass.

## This documentation

- Tool: Cursor coding agent.
- Task: the Milestone 2 documents in this pull request (the report, the SRS changelog, the design note, the test plan, the API examples, the release notes, and this file).
- Level of reliance: high for the first draft of the prose. The facts are taken from the repo, the issues, pull requests #7, #20 and #21, the ADRs, a local `pytest -v` run, local calls to the API, and HTTP calls to the live site. The tool was not asked to invent a test count or an example body.
- How it was validated and what I still have to do: the 30 November transcript was 39 passed. `docs/test-results.txt` is the 6 December run. It was 113 passed, then 112 after the counter test was removed. The reflection file `reports/milestone_review_m2.md` was deleted in commit `125f3e7`. The Milestone 2 report that is still in the repo is `reports/m2_ileri.md`. The user-test Result column is still empty, and the demo video link is still missing.

## Multipart crafts

- Tool: Cursor cloud agent.
- Task: issue #27, FR-28. A poster can add and remove parts on the craft form. Each part has a name, a material, a color, and a short detail. The parts show on the post page. A craft with no parts still publishes. The rows are a new `craft_parts` table, because `create_all` does not add a column. ADR 015. ADR 016 is left for category-specific fields, so the form block is its own section and the list code is `frontend/parts.js`.
- Level of reliance: major generation. The cloud agent wrote the table, the save path, the form, the tests, the ADR, and this note.
- How it was validated and what I changed: I review this before merging. I read ADR 015 against the `create_all` limit (a new table, not a new column on `crafts` or on `craft_details`). I run `pytest -v` from `backend/` and expect `backend/tests/test_parts.py` to pass with the rest of the suite. Those tests publish with a photo and a size (height and width, plus a unit), because a published post needs both (FR-23, FR-27). I log in, add two parts, remove one, publish, and check the post page. A craft with the parts section left empty still publishes. I do not treat the generated code as correct until those checks pass.

## Stories and comments on a post

- Tool: Cursor cloud agent.
- Task: issue #28. On a published post, two flat lists. A story is a logged-in user's own experience with the same craft or a similar one. A comment is an ordinary note. Neither one is the author's backstory, and neither one has replies. New tables `craft_stories` and `craft_comments`, so `create_all` creates them. The writer can delete their own entry. An admin can delete any.
- Level of reliance: major generation. The cloud agent wrote the routes, the section on the post page, the tests, the ADR, and this note.
- How it was validated and what I changed: I review this before merging. The tests I expect to walk are `backend/tests/test_stories_comments.py`: create, list newest first, delete my own, cannot delete someone else's, an admin can delete, a missing token is 401, empty text is 422. The backstory field is not written by these routes. The reason for two new tables is ADR 012. Analytics is ADR 010. Photos are ADR 011. Where I disagree with the agent after that review, I change the code and I say so here.

## Category-specific fields

- Tool: Cursor cloud agent.
- Task: issue #29, FR-29. When a category is picked, the form shows that category's optional dropdowns (Textiles, Pottery, Carving, Jewelry, Painting, Embroidery, Metalwork). Each dropdown has Other and a short text box. Filled answers show on the post. They do not block publishing. New table `craft_category_fields`, because `create_all` will not add columns to `crafts` or to `craft_details`. The form code is `frontend/category-fields.js`, kept out of the size section. ADR 016. ADR 015 is left for issue #27.
- Level of reliance: major generation. The cloud agent wrote the table, the checks, the page, the tests, and this note.
- How it was validated and what I changed: I review this before merging. The tests I expect to walk are `backend/tests/test_category_fields.py`: the lists, a publish with no answers, saved textile answers on the post, Other as typed text, a rejected long or unknown field, switching category, a rejected publish that leaves the saved answers, and Metalwork after that category is added. Publishing in those tests still saves a draft, uploads one photo, and sends a size. I also pick a category on the form and check that only that category's fields show, then Other, then the answers on the post. Where I disagree with the agent after that review, I change the code and I say so here.

## Analytics chart

The numbers themselves are under Admin traffic numbers above. This heading is the graph, so it is easy to find on its own.

- Tool: Cursor cloud agent. Same follow-up as that section.
- Task: `days` on `GET /api/admin/analytics`, one count per UTC day for visits, new users, and new published posts, and `drawTrafficChart` in `frontend/app.js`. The drawing is an inline SVG of those three lines for the last 30 UTC days, including a day that is zero. Chart.js was not added. ADR 010 says why the SVG is the graph.
- Level of reliance: major generation. The tool wrote the series and the SVG.
- How it was validated and what I still have to do: I still need to read `drawTrafficChart` and check that a quiet day sits on zero. I have not changed the drawing after the tool wrote it.

## Final milestone documents

- Tool: Cursor coding agent.
- Task: the final submission index in `deliverables/README.md`, the three curl flows in `docs/api-examples.md` (draft and photo through size, parts, category answers, and an area; stories and comments; the visit rows and the admin chart data), the wiki home draft in `deliverables/WIKI_HOME.md`, and this section. No application code in this pass.
- Level of reliance: high for the wording. The paths and the field names are taken from the routers and the schemas. I also called `GET /api/category-fields` and `GET /api/crafts?category=Textiles` on the live site, so the shapes in the examples match what is deployed. The tool was not asked to change the app.
- How it was validated and what I still have to do: I read the curl against `backend/app/routers/` and `backend/app/schemas.py`. The wiki home is published. The 6 December pass replaced the example bodies with JSON from a local run. I still need to cut the v0.9 tag on GitHub after this branch is merged, upload the report PDF (11 December), and add the demo link (8 December). The test login is not in these files. It is on Moodle.

## Email verification and the login page

- Tool: Cursor cloud agent. Commit `dacebc5`.
- Task: FR-30, ADR 017. A new account stays unverified until the person opens a one-time link (24 hours). The link is emailed with SMTP, or written to the log when `SMTP_HOST` is unset. Login refuses an unverified account. Resend is once a minute. Existing accounts with no row in `email_verifications` stay able to log in, including the seeded admin and the demo login from the environment. The login and register page no longer shows the demo account, a prefilled password, a "try the demo" line, or the note that verification is skipped. There is no forgot-password feature, so that note is gone too. The page keeps email, password, log in, the link to register, and resend.
- Level of reliance: major generation. The cloud agent wrote the table, the mail helper, the routes, the page, the tests, the ADR, and this note.
- How it was validated and what I changed: I review this before I rely on it. I read `backend/app/email_verify.py` and `backend/app/mail.py` against ADR 017, including why a missing row counts as verified (`create_all` will not add a column on `users`). I run `pytest -v` from `backend/` and expect `backend/tests/test_email.py` to pass with the rest of the suite. Those tests register, refuse login, open the token, then log in; they also cover an expired token, a bad token, resend, and a user with no verification row. Publishing tests still upload a photo and send a size, because `register` in `test_api.py` verifies before it returns a token. On Render I still have to set `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, and `APP_BASE_URL`. A Gmail app password or a free Brevo SMTP sender both work. I do not treat the generated code as correct until those checks pass.

## Color picker on the Colors field

- Tool: Cursor cloud agent. Commit `8fa4ccc`.
- Task: FR-31, ADR 018. On New Craft and Edit, a native color picker sits next to the Colors box. Closing the wheel, or clicking Add color, adds a chip with a swatch. The chip can be removed. Typed names still work. The saved value stays the existing `crafts.colors` string: the nearest name from a short list, then the hex, for example `clay #c2755a`. Search includes that column. The post page draws a swatch when the text has a hex or a known name. Older plain text still displays. No new column, because `create_all` will not add one on Render Postgres.
- Level of reliance: major generation. The cloud agent wrote the page, the search change, the tests, the ADR, and this note.
- How it was validated and what I changed: I review this before I rely on it. I read `frontend/colors.js` and ADR 018, including why the value stays in `crafts.colors`. I run `pytest -v` from `backend/` and expect `backend/tests/test_colors.py` to pass with the rest of the suite. Those tests store `clay #c2755a`, find it by name and by hex, leave the seeded kilim text as `Madder red, indigo, natural`, keep a draft out of search, and still reject a publish with colors empty. Publishing in the other tests still needs a photo and a size. On the form I pick a color, type a name, remove a chip, edit an old post, and open that post to see the swatches. I do not treat the generated code as correct until those checks pass.
- Follow-up, same tool, commit `f88360b`: the native color input was wrong on macOS. The Colors panel stays open and fires a change on every drag, so each nudge added a chip (`clay #bd9953`, `clay #bd9955`, …). The follow-up replaces that control with a canvas wheel in a small popup. Hue is the angle, saturation is the distance from the center, lightness is a slider. The preview shows the nearest name and the hex. The box changes only when Add is pressed, then the popup closes. Cancel adds nothing. The same hex, or the same name plus hex, is not added twice. Storage and search are unchanged. ADR 018 records why the native control was dropped.
- Follow-up, same tool, commit `5f05e65`: readers of a post see the swatch and the color name only, never the hex and never a tooltip with it. A stored value that is only a hex is shown as the nearest name. The saved string stays `name #hex`, search is unchanged, and the New/Edit chips still show the hex to the author.

## Demo account and the tests that log in

- Tool: Cursor cloud agent, in the same commits as email verification and the color picker (`dacebc5`, `8fa4ccc`).
- Task: keep the seeded demo login working, and keep the older tests able to log in. `backend/app/seed.py` still creates `DEMO_EMAIL` / `DEMO_PASSWORD` (default `atakan@example.com` / `password`) with no row in `email_verifications`, so that account counts as already verified. The sample craft text was not rewritten. `register` in `backend/tests/test_api.py` now opens the verification link before it returns a token. New test modules are `backend/tests/test_email.py` and `backend/tests/test_colors.py`. The login page no longer prints the demo email or password.
- Level of reliance: major generation for the two test modules and for the change to `register`. The seed edit is a comment on the existing demo user, not a new set of sample posts.
- How it was validated and what I changed: I review this before I rely on it. I read the seed comment against ADR 017. I run `pytest -v` from `backend/` and expect the email tests, the color tests, and the older tests that call `register` to pass together. I also log in as the seeded account on a fresh database and confirm it is not asked to verify.

## Code-freeze docs on 6 December 2026

- Tool: Cursor coding agent.
- Task: docs only, for the v0.9 freeze. Link ADR 017 and ADR 018, plus the user stories, stakeholders, the Milestone 2 report, and the run instructions, from `deliverables/README.md` and from the wiki home. The v0.9 line names <https://github.com/atakanileri/SWE573/releases/tag/v0.9> (pre-release on main, cut at code freeze). Replace `docs/test-results.txt` with the 6 December `pytest -v` transcript. Put real JSON, cut after 20 lines where the body is longer, into the three scenarios in `docs/api-examples.md`. State the Docker, Compose, and Python versions I actually ran, and the `SMTP_*`, `APP_BASE_URL`, `DEMO_EMAIL`, and `DEMO_PASSWORD` variables. Take the counter button out of the run instructions, because it is not on the page. No application code and no test code in this pass.
- Level of reliance: high for the wording. The pass count, the versions, and the JSON bodies are copied from commands I ran. The tool was not asked to invent a response.
- How it was validated and what I changed: `pytest -v` in `backend/` was 113 passed and 1 warning. `docker compose run --rm --build web pytest -v` was the same. `docker compose up --build` from a clean checkout served `/health` and the demo login. `uvicorn app.main:app --reload --port 8000` from `backend/` did the same. The live `/openapi.json` has the same paths as this repo, and nothing is marked deprecated, so I did not mark a route in the code. I still have to cut the v0.9 tag on GitHub after this branch is merged, upload the report PDF (11 December), and add the demo link (8 December). Test credentials stay on Moodle.

On 6 December 2026 the same tool removed `GET /api/counter` and `POST /api/counter`, the router, the `Counter` model, and the test that only existed for them. The page did not call those routes. The `counter` table was not dropped. I checked the other OpenAPI paths against the frontend, and the rest are still used.

## Final report (December 2026)

- Tool: SWE Hoca (Grok Bot).
- Task: Drafting the final report (`deliverables/`) from the repository at the `v0.9` tag, the git history, the public issues and pull requests, and the course specification. While doing this it ran `pytest -v` in Docker and in a plain Python venv, ran `docker compose up --build` from a fresh clone, captured the three API scenarios and the user-manual screenshots against that local Docker copy, and made only read-only calls to the live site (`/health`, `/openapi.json`, logging in with the documented test account, and listing crafts). It did not change the repository or the live database.
- Level of reliance: Major. The first draft of the report text, tables and figures was generated.
- How it was validated and what I changed: I read every section, checked each requirement status against the code and tests, filled in the `[ATAKAN: ...]` parts myself and rewrote anything that was not exactly how I would describe it. The numbers in the report (test counts, endpoint counts, PR and issue numbers, dates) come from real commands run on 10 December 2026, and I re-ran the tests myself before submitting.
