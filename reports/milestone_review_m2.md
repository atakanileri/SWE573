# Milestone review — Milestone 2

[Name Surname]
SWE 573, Indigenous Crafts & Arts

This is the draft for the separate Moodle assignment, due 5 December 2026. It is in the repo so the links stay next to the code. The reflection at the bottom is a draft I still have to rewrite in my own words before I submit it.

The MVP report, with the full requirement table, is `reports/m2_ileri.md`.

## Project status

The public site is up at <https://indigenous-crafts-69l9.onrender.com>. Swagger is at <https://indigenous-crafts-69l9.onrender.com/docs>. The test login `atakan@example.com` / `password` works, and that account is the admin. I checked that on 30 November 2026 (see the deployment section).

What a visitor can do today, once the report branch is on the deployed site: log in, browse and open published crafts, search and filter, favorite, publish a craft, save a private draft and publish it later, propose a tag or category for the admin to approve, and report a post. The demo admin can dismiss a report or hide the post, then restore or delete it. The release name for this cut is 0.2.0-beta, tag `milestone-2`. Suggested release text: `docs/release-notes-0.2.0-beta.md`. Pre-release link: <https://github.com/atakanileri/SWE573/releases/tag/milestone-2>.

Report review is [pull request #22](https://github.com/atakanileri/SWE573/pull/22) (merge `0f88b3c`, feature commit `46f2bbf`). The status table in `reports/m2_ileri.md` marks FR-20 and FR-21 completed. That assumes the merge, which has happened, and it assumes the live site is serving that commit before the tag. Just after the merge, the live host still did not list `/api/admin/reports`.

## Requirements addressed, with evidence

Completed in the status table means documented, tested, and deployed. The table and the links are in `reports/m2_ileri.md`. The short list:

- Login, and pages that require it. [ADR 003](https://github.com/atakanileri/SWE573/blob/main/docs/adr/003-auth.md), [test_login_and_seeded_feed](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_api.py#L120), live site.
- Create and browse crafts, including the location-required rule. [check_rules](https://github.com/atakanileri/SWE573/blob/main/backend/app/routers/crafts.py#L56), [test_publish_requires_location_and_real_tags](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_api.py#L187).
- Drafts, private to the author. [ADR 005](https://github.com/atakanileri/SWE573/blob/main/docs/adr/005-api.md), [pull request #20](https://github.com/atakanileri/SWE573/pull/20), [test_drafts.py](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_drafts.py).
- Official tags, proposals, approve and reject. [ADR 008](https://github.com/atakanileri/SWE573/blob/main/docs/adr/008-tag-approval.md), [pull request #21](https://github.com/atakanileri/SWE573/pull/21), [test_tag_approval.py](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_tag_approval.py).
- Report a post, and admin dismiss / hide / restore / delete. [ADR 009](https://github.com/atakanileri/SWE573/blob/main/docs/adr/009-reports.md), [moderation.py](https://github.com/atakanileri/SWE573/blob/main/backend/app/routers/moderation.py), [test_reports.py](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_reports.py). Counted as done assuming commit `46f2bbf` is merged.
- Favorites, search, edit and delete of your own post, hashed passwords, hidden emails. Tests are named in the status table.
- Docker, and a deployed site. [ADR 006](https://github.com/atakanileri/SWE573/blob/main/docs/adr/006-docker.md), [ADR 007](https://github.com/atakanileri/SWE573/blob/main/docs/adr/007-deploy.md).

Pytest on 30 November 2026: 39 passed, on commit `46f2bbf`. Transcript: `docs/test-results.txt`.

## Deferred or dropped, and why

Nothing in the SRS was dropped. The wording is the Milestone 1 list. The changelog in `docs/requirements.md` says that.

Deferred, with a reason:

- **Analytics (FR-22, issue #17).** Not started. The orange counter is a single demo row, not visits or new users. I have not decided the exact numbers beyond the examples in the requirement, and that question is still open in the SRS.
- **A real map (FR-15, issue #18).** Not started. The page shows the mockup's grey grid and a pin. The location text is stored, and publishing without it is blocked (FR-07, which is done). Exact point versus a rough area is still an open question.
- **Email verification and password reset (FR-01, FR-03).** No mail server. ADR 003 records the stub. I am not calling FR-01 completed.
- **Required photo (FR-23).** The field is an optional URL. Upload and the "must have a photo" rule are not built.
- **Backups (NFR-08)** and **image resizing (NFR-06).** Not built. ADR 006 and ADR 007 say the volume and the free database are not a backup.
- **Rename or delete of an official tag.** Left out on purpose. Posts store the name as text, so a rename would not match old posts. ADR 008. Add, approve, and reject are what issue #15 required, and those are done.

## Design changes, and the reasoning

Milestone 1 did not pick a stack. The open questions in the SRS said so. The prototype picked Python and FastAPI, a plain page, and SQLite, written up in ADR 001, ADR 002, and ADR 004. Django was the alternative I wrote down. The API and the `/docs` page were the thing I had to show, and Django would have made that an add-on, so the prototype stayed on FastAPI.

The deploy changed the database for the public site only. Render's free web service does not keep a disk, so a SQLite file would disappear when the service slept. Postgres on Render, SQLite at home. ADR 007. The models did not change for that. The URL did.

The constraint I keep hitting is `create_all`. It creates a missing table and does not add a column to a table that already has rows. That is why drafts are `crafts.status` set to `draft`, why a hidden post is the same column set to `hidden`, and why tags and admins are the new tables `vocabulary` and `admins`. A role column on `users`, or a status column on `reports`, would have worked in a new SQLite file and done nothing on Render. Resolving a report deletes the row. ADR 005, ADR 008, and ADR 009. The diagram is linked from `docs/design.md` (`docs/diagrams/architecture.md`, `docs/diagrams/data-model.md`).

## Test coverage

What is covered: the API, on a fresh SQLite file, through FastAPI's test client. Health, auth, the feed, create, the location rule, drafts, permissions, search, favorites, reports (file, dismiss, hide, restore, delete, 403), logout, proposals, and the env-var helpers. 39 tests, all passing on 30 November 2026 against commit `46f2bbf`. `docs/test-plan.md` lists them by file. `docs/test-results.txt` is the transcript.

What is not covered, and why: no browser tests, so preview, the phone layout, and keyboard use are not in pytest. Postgres is not started by the suite. One test checks that a Render URL is rewritten to the psycopg driver. The live site is the Postgres run. Features that are not built (analytics, a real map, image resizing) have no tests, because there is no behavior to assert.

User tests: a manual script on the live site is in `docs/test-plan.md`. The Result column is empty until I do the clicks. I did check the live API on 30 November (login, feed, tags, the draft-status rule). That is written in the same file, separate from the blank column, so I am not marking a UI step passed from an HTTP call.

## Deployment status

- URL: <https://indigenous-crafts-69l9.onrender.com>
- Swagger: <https://indigenous-crafts-69l9.onrender.com/docs>
- Dockerized: yes. Render builds the repo `Dockerfile`. Locally, `docker compose up --build`. ADR 006 and ADR 007.
- Database there: Postgres. Locally: SQLite.
- Checked on 30 November 2026, against the host as it was that morning: `/health` was ok, the test login returned the admin user, the feed started with "Hand-woven Yörük kilim", and the OpenAPI paths included proposals. They did not yet include `/api/admin/reports`. That arrives with commit `46f2bbf`.
- Report moderation is counted in the requirement table on the assumption that commit is merged and deployed before the tag.

Known issues on that host, as I saw it that morning:

- The free web service sleeps, and the first visit after that can be slow. ADR 007.
- The free database expires and is not backed up.
- `/docs` still reports the application version as 0.1.0. The milestone tag is 0.2.0-beta.
- Analytics and a real map are not on this deploy. Report moderation was not on the host yet either. It is in commit `46f2bbf`, which this review counts once that commit is deployed.

## Reflection

**Draft. Rewrite this before the 5 December submission. These are prompts, not the text I want to hand in.**

The part I can explain without notes is the path from the Publish button to `check_rules`, why a draft is a status instead of a new column, and why hiding a report sets that same column to `hidden` and deletes the report row. I should say the draft and the report out loud once before the demo, on the live site, after `46f2bbf` is deployed. The part I am less comfortable walking through is anything I have marked partial, especially email, because a question there will land on a gap. I want the demo to be the kilim, a draft, a tag proposal, and one report, since those are the rules I can point at in a test.

## Plan to the final milestone

The final milestone on GitHub is "Deployed Project", issue #19, due 8 December 2026. The site is already deployed. What is left is the work this MVP does not contain, then the final report.

- Finish issue #17, basic traffic numbers, after I decide what "visits" means. The SRS question is still open.
- Issue #18, a real map, and the open question about an exact point versus a rough area.
- Issue #16 is merged in pull request #22. The deploy of the admin routes was not on the live host yet when I checked. The milestone table already counts the feature, assuming that deploy.
- The gaps that have no issue number yet: real email verification, password reset, a required photo, backups, image resizing.
- The final report and a last pass on the README. The user-test results and this reflection have to be filled in before 5 December, which is earlier than the final milestone.

## AI usage

Cursor's coding agent wrote the implementation after Milestone 1. Commit `35a5927` is co-authored by `ahesteinternal`, the account the tool ran under. I did not rewrite that history. The ADRs are where the decisions are, and pytest is how I check the routes. This review and the Milestone 2 docs were drafted with the tool as well, from the repo and from the test run and the live site. The record, with the task and how it was checked, is `AI_USAGE.md`. The short version is also in `reports/m2_ileri.md`.
