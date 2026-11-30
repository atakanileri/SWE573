# Milestone 2 report — MVP

[Name Surname]
SWE 573, Indigenous Crafts & Arts
30 November 2026

This is the Milestone 2 (MVP) report. The release for this milestone is **0.2.0-beta**, tag `milestone-2`. The text to paste into the GitHub pre-release is [docs/release-notes-0.2.0-beta.md](https://github.com/atakanileri/SWE573/blob/cursor/m2-mvp-docs-4249/docs/release-notes-0.2.0-beta.md).

Demo video: [demo video link]

## Links

- Repository: <https://github.com/atakanileri/SWE573>
- Deployment: <https://indigenous-crafts-69l9.onrender.com>
- Swagger: <https://indigenous-crafts-69l9.onrender.com/docs>
- Pre-release: <https://github.com/atakanileri/SWE573/releases/tag/milestone-2>
- Test login: `atakan@example.com` / `password` (this account is also the admin)

## Summary

The site lets a logged-in person browse indigenous crafts, open a post, publish one, or save a draft and finish it later. They can propose a tag or category. The demo account can approve or reject it. The backend is FastAPI and SQLAlchemy. The page is plain HTML, CSS, and JavaScript, served by that same process. Locally and in Docker Compose the database is SQLite. The public site is on Render and uses Postgres.

The first running version landed in [pull request #7](https://github.com/atakanileri/SWE573/pull/7) (merged 23 November 2026), including the Render deploy. Drafts are [pull request #20](https://github.com/atakanileri/SWE573/pull/20), which closed [issue #14](https://github.com/atakanileri/SWE573/issues/14). Tag approval is [pull request #21](https://github.com/atakanileri/SWE573/pull/21), which closed [issue #15](https://github.com/atakanileri/SWE573/issues/15). The design notes are in `docs/adr/`. The picture of the system is in [docs/design.md](https://github.com/atakanileri/SWE573/blob/cursor/m2-mvp-docs-4249/docs/design.md).

On 30 November 2026 the live site answered `GET /health`, the test login worked and `is_admin` was true, and the OpenAPI page listed the craft and proposal routes. Details are in the [test plan](https://github.com/atakanileri/SWE573/blob/cursor/m2-mvp-docs-4249/docs/test-plan.md).

A few Must items are still open. Analytics ([issue #17](https://github.com/atakanileri/SWE573/issues/17)) and a real map ([issue #18](https://github.com/atakanileri/SWE573/issues/18)) are not started. Email verification is a stub. A photo is an optional URL, not a required upload.

Reporting is in [pull request #22](https://github.com/atakanileri/SWE573/pull/22) (merged 30 November 2026, merge commit `0f88b3c`, feature commit `46f2bbf`). A person reports a published post, and the admin can dismiss, hide, restore, or delete. The routes are `POST /api/crafts/{id}/reports`, `GET /api/reports`, `GET /api/admin/reports`, `POST /api/admin/reports/{id}/dismiss`, `POST /api/admin/reports/{id}/hide`, `GET /api/admin/hidden`, `POST /api/admin/crafts/{id}/restore`, and `DELETE /api/admin/crafts/{id}`. ADR 009 and `backend/app/routers/moderation.py` came in with that pull request. **The status table below counts this as completed. It assumes pull request #22 is merged, which it now is, and it assumes Render has deployed that commit before the 0.2.0-beta tag.** Just after the merge, the live OpenAPI still listed only `POST /api/crafts/{id}/reports` and `GET /api/reports`. The admin routes were not on the host yet. Issue #16 itself was still open.

## Requirement status

A requirement is **completed** only when it is written down, covered by a test, and present on the deployed site. Otherwise it is **partial** or **not started**. #17 and #18 are not started.

**Assumption for issue #16.** FR-20 and FR-21 are marked completed because [pull request #22](https://github.com/atakanileri/SWE573/pull/22) is on `main` and `pytest -v` on commit `46f2bbf` was 39 passed. The table assumes that commit is what gets deployed before the release. A check of the live OpenAPI just after the merge did not list the admin routes yet.

The code and test links point at `main`. "Live" means <https://indigenous-crafts-69l9.onrender.com> unless the cell says Swagger.

| ID | Requirement | Status | Code | Test | Live | Issue |
|---|---|---|---|---|---|---|
| FR-01 | Register with email, and verify it before login | partial | [auth.py](https://github.com/atakanileri/SWE573/blob/main/backend/app/auth.py) | [test_register_and_reject_duplicate](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_api.py#L148) | [Swagger](https://indigenous-crafts-69l9.onrender.com/docs) | [#10](https://github.com/atakanileri/SWE573/issues/10), [#7](https://github.com/atakanileri/SWE573/pull/7) |
| FR-02 | Log in and stay logged in | completed | [auth.py](https://github.com/atakanileri/SWE573/blob/main/backend/app/auth.py), [app.js](https://github.com/atakanileri/SWE573/blob/main/frontend/app.js#L7) | [test_login_and_seeded_feed](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_api.py#L120) | [site](https://indigenous-crafts-69l9.onrender.com) | [#10](https://github.com/atakanileri/SWE573/issues/10) |
| FR-03 | Log out, and reset a forgotten password by email | partial | [logout](https://github.com/atakanileri/SWE573/blob/main/backend/app/routers/auth_routes.py) | [test_logout_makes_the_token_useless](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_api.py#L309) | [site](https://indigenous-crafts-69l9.onrender.com) | [#10](https://github.com/atakanileri/SWE573/issues/10) |
| FR-04 | Content only for logged-in users | completed | [crafts.py](https://github.com/atakanileri/SWE573/blob/main/backend/app/routers/crafts.py) | [test_crafts_require_login](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_api.py#L114) | [site](https://indigenous-crafts-69l9.onrender.com) | [#10](https://github.com/atakanileri/SWE573/issues/10) |
| FR-05 | Create a craft from New Craft | completed | [index.html](https://github.com/atakanileri/SWE573/blob/main/frontend/index.html), [crafts.py](https://github.com/atakanileri/SWE573/blob/main/backend/app/routers/crafts.py) | [test_create_craft_appears_in_the_feed](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_api.py#L169) | [site](https://indigenous-crafts-69l9.onrender.com) | [#11](https://github.com/atakanileri/SWE573/issues/11) |
| FR-06 | Post fields (title through location, optional note) | completed | [models.py](https://github.com/atakanileri/SWE573/blob/main/backend/app/models.py#L53) | [test_create_craft_appears_in_the_feed](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_api.py#L169) | [Swagger](https://indigenous-crafts-69l9.onrender.com/docs) | [#9](https://github.com/atakanileri/SWE573/issues/9) |
| FR-07 | Cannot publish without a location | completed | [check_rules](https://github.com/atakanileri/SWE573/blob/main/backend/app/routers/crafts.py#L56) | [test_publish_requires_location_and_real_tags](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_api.py#L187) | [Swagger](https://indigenous-crafts-69l9.onrender.com/docs) | [#9](https://github.com/atakanileri/SWE573/issues/9) |
| FR-08 | Preview before publishing | partial | [preview](https://github.com/atakanileri/SWE573/blob/main/frontend/app.js#L600) | no automated test | [site](https://indigenous-crafts-69l9.onrender.com) | [#11](https://github.com/atakanileri/SWE573/issues/11) |
| FR-09 | List of my posts and my drafts | completed | [crafts.py](https://github.com/atakanileri/SWE573/blob/main/backend/app/routers/crafts.py) | [test_save_an_incomplete_draft_and_keep_it_private](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_drafts.py#L69) | [site](https://indigenous-crafts-69l9.onrender.com) | [#14](https://github.com/atakanileri/SWE573/issues/14), [#20](https://github.com/atakanileri/SWE573/pull/20) |
| FR-10 | Edit or delete my own posts | completed | [crafts.py](https://github.com/atakanileri/SWE573/blob/main/backend/app/routers/crafts.py) | [test_only_the_author_can_edit_or_delete](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_api.py#L245) | [Swagger](https://indigenous-crafts-69l9.onrender.com/docs) | [#7](https://github.com/atakanileri/SWE573/pull/7) |
| FR-23 | At least one photo before publishing | partial | [image URL](https://github.com/atakanileri/SWE573/blob/main/backend/app/models.py#L60) | [bad URL is rejected](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_api.py#L204) | [site](https://indigenous-crafts-69l9.onrender.com) | no separate issue yet |
| FR-11 | Save a draft and publish later | completed | [status field](https://github.com/atakanileri/SWE573/blob/main/backend/app/models.py#L71) | [test_edit_a_draft_then_publish_it_when_it_is_complete](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_drafts.py#L143) | [site](https://indigenous-crafts-69l9.onrender.com) | [#14](https://github.com/atakanileri/SWE573/issues/14), [#20](https://github.com/atakanileri/SWE573/pull/20) |
| FR-12 | Only the author can see a draft | completed | [crafts.py](https://github.com/atakanileri/SWE573/blob/main/backend/app/routers/crafts.py) | [test_draft_is_private_until_the_author_publishes_it](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_api.py#L212) | [Swagger](https://indigenous-crafts-69l9.onrender.com/docs) | [#14](https://github.com/atakanileri/SWE573/issues/14), [#20](https://github.com/atakanileri/SWE573/pull/20) |
| FR-13 | Browse published posts and open one | completed | [crafts.py](https://github.com/atakanileri/SWE573/blob/main/backend/app/routers/crafts.py) | [test_login_and_seeded_feed](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_api.py#L120) | [site](https://indigenous-crafts-69l9.onrender.com) | [#9](https://github.com/atakanileri/SWE573/issues/9), [#11](https://github.com/atakanileri/SWE573/issues/11) |
| FR-14 | Search, and filter by tag or category | completed | [crafts.py](https://github.com/atakanileri/SWE573/blob/main/backend/app/routers/crafts.py) | [test_search_and_category_filter](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_api.py#L265) | [site](https://indigenous-crafts-69l9.onrender.com) | [#7](https://github.com/atakanileri/SWE573/pull/7) |
| FR-15 | Location shown on a map | not started | placeholder pin in [app.js](https://github.com/atakanileri/SWE573/blob/main/frontend/app.js) | no test | [site](https://indigenous-crafts-69l9.onrender.com) | [#18](https://github.com/atakanileri/SWE573/issues/18) |
| FR-16 | Pick tags and categories from the official list | completed | [vocabulary](https://github.com/atakanileri/SWE573/blob/main/backend/app/models.py#L109) | [test_posters_pick_from_the_official_list](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_tag_approval.py#L23) | [Swagger](https://indigenous-crafts-69l9.onrender.com/docs) | [#15](https://github.com/atakanileri/SWE573/issues/15), [#21](https://github.com/atakanileri/SWE573/pull/21) |
| FR-17 | Propose a tag or category; it stays pending | completed | [proposals.py](https://github.com/atakanileri/SWE573/blob/main/backend/app/routers/proposals.py#L84) | [test_a_proposal_stays_pending_until_an_admin_approves_it](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_tag_approval.py#L49) | [Swagger](https://indigenous-crafts-69l9.onrender.com/docs) | [#15](https://github.com/atakanileri/SWE573/issues/15), [#21](https://github.com/atakanileri/SWE573/pull/21) |
| FR-18 | Admin adds names, and approves or rejects | completed | [admins](https://github.com/atakanileri/SWE573/blob/main/backend/app/models.py#L135), [proposals.py](https://github.com/atakanileri/SWE573/blob/main/backend/app/routers/proposals.py) | [test_a_non_admin_cannot_approve_or_reject](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_tag_approval.py#L122) | [Swagger](https://indigenous-crafts-69l9.onrender.com/docs) | [#15](https://github.com/atakanileri/SWE573/issues/15), [#21](https://github.com/atakanileri/SWE573/pull/21) |
| FR-19 | Like or favorite a post | completed | [crafts.py](https://github.com/atakanileri/SWE573/blob/main/backend/app/routers/crafts.py) | [test_favorite_and_report](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_api.py#L283) | [Swagger](https://indigenous-crafts-69l9.onrender.com/docs) | [#7](https://github.com/atakanileri/SWE573/pull/7) |
| FR-20 | Report a post, with a written explanation | completed | [reports route](https://github.com/atakanileri/SWE573/blob/main/backend/app/routers/crafts.py) | [test_a_user_can_report_a_published_post_once](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_reports.py#L24) | assumes deploy of `46f2bbf` | [#16](https://github.com/atakanileri/SWE573/issues/16) |
| FR-21 | Admin reviews reports and can hide, restore, or delete a post | completed | [moderation.py](https://github.com/atakanileri/SWE573/blob/main/backend/app/routers/moderation.py) | [test_admin_can_hide_restore_and_delete_a_reported_post](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_reports.py#L103) | assumes deploy of `46f2bbf` | [#16](https://github.com/atakanileri/SWE573/issues/16) |
| FR-22 | Admin traffic numbers | not started | no code | no test | not deployed | [#17](https://github.com/atakanileri/SWE573/issues/17) |
| NFR-01 | Hashed passwords, HTTPS, server-side validation | completed | [hash_password](https://github.com/atakanileri/SWE573/blob/main/backend/app/auth.py#L40) | [test_wrong_password](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_api.py#L140), [test_publish_requires_location_and_real_tags](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_api.py#L187) | [https site](https://indigenous-crafts-69l9.onrender.com) | [#7](https://github.com/atakanileri/SWE573/pull/7) |
| NFR-02 | Role and ownership checks | partial | [crafts.py](https://github.com/atakanileri/SWE573/blob/main/backend/app/routers/crafts.py), [proposals.py](https://github.com/atakanileri/SWE573/blob/main/backend/app/routers/proposals.py) | [test_only_the_author_can_edit_or_delete](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_api.py#L245) | [Swagger](https://indigenous-crafts-69l9.onrender.com/docs) | [#7](https://github.com/atakanileri/SWE573/pull/7), [#21](https://github.com/atakanileri/SWE573/pull/21) |
| NFR-03 | Emails stay hidden; drafts stay private | completed | [schemas.py](https://github.com/atakanileri/SWE573/blob/main/backend/app/schemas.py) | [test_login_and_seeded_feed](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_api.py#L120), [test_drafts.py](https://github.com/atakanileri/SWE573/blob/main/backend/tests/test_drafts.py) | [Swagger](https://indigenous-crafts-69l9.onrender.com/docs) | [#20](https://github.com/atakanileri/SWE573/pull/20) |
| NFR-04 | Works on phones and desktops | partial | [styles.css](https://github.com/atakanileri/SWE573/blob/main/frontend/styles.css#L416) | no automated test | [site](https://indigenous-crafts-69l9.onrender.com) | [#11](https://github.com/atakanileri/SWE573/issues/11) |
| NFR-05 | Basic accessibility | partial | [index.html](https://github.com/atakanileri/SWE573/blob/main/frontend/index.html) | no automated test | [site](https://indigenous-crafts-69l9.onrender.com) | — |
| NFR-06 | Quick pages, and resized images | not started | no image processing | no test | not deployed | — |
| NFR-07 | Automated tests and a README | completed | [tests/](https://github.com/atakanileri/SWE573/tree/main/backend/tests), [README](https://github.com/atakanileri/SWE573/blob/cursor/m2-mvp-docs-4249/README.md) | [docs/test-results.txt](https://github.com/atakanileri/SWE573/blob/cursor/m2-mvp-docs-4249/docs/test-results.txt) | [repo](https://github.com/atakanileri/SWE573) | [#13](https://github.com/atakanileri/SWE573/issues/13) |
| NFR-08 | Docker, and regular backups | partial | [Dockerfile](https://github.com/atakanileri/SWE573/blob/main/Dockerfile), [docker-compose.yml](https://github.com/atakanileri/SWE573/blob/main/docker-compose.yml) | Docker command in the README. PR #21 reported 35 passed that way. No backup test | [site](https://indigenous-crafts-69l9.onrender.com) runs the image | [#12](https://github.com/atakanileri/SWE573/issues/12) |

Notes, so the table does not over-claim:

- FR-01 is partial because register and login work, and the verification email does not. ADR 003. The register response says the check is stubbed. There is a test that the note contains "stubbed".
- FR-03 is partial because logout works and is tested. The login card says password reset is not in this version. There is no reset route.
- FR-07 is the "you must type a location" rule, and that is done. FR-15 is the map. The page still draws the mockup's grey grid and a pin. I am not counting that as FR-15.
- FR-08 is on the page and it does not call the API. Pytest never clicks it.
- FR-18 is completed for add, approve, and reject, which is what issue #15 asked for, and those paths are tested and on the live API. Renaming or deleting an official name is left out. ADR 008. Posts store the name as text.
- FR-20 and FR-21 are completed on the assumption in the note above the table. One open report per person per published post. Dismiss deletes the row and leaves the post up. Hide sets `status` to `hidden` and deletes the open reports. Restore sets it back to `published`. `DELETE /api/admin/crafts/{id}` deletes any post. A non-admin gets 403. The reporter's email is not in the admin queue. There is no history of a resolved report, because the table has no status column (`create_all` would not add one). ADR 009. Issue #16's own checklist is hide, restore, and delete. There is no separate screen for an admin to rewrite the text of someone else's post.
- FR-23 is partial. An image URL can be stored, and a non-http URL is rejected. Publishing with an empty URL succeeds. There is no upload.
- NFR-01: the deployed site is HTTPS because Render terminates TLS. The container speaks HTTP. ADR 006 and ADR 007. Passwords are hashed with PBKDF2 in `auth.py`. I do not have a test that reads the hash out of the database.
- NFR-02 is partial because author checks, the admin check on proposals, and the admin check on reports are tested. The analytics page is not built, so that admin page is not checked.
- NFR-04 and NFR-05 have some of the markup and the CSS breakpoints. I have not recorded a phone pass or an accessibility pass. They are in the user-test script as a step to fill in.
- NFR-06 is not started. I have not measured load time, and nothing resizes images.
- NFR-08 is partial. Docker is how the app starts, and the live site is that image. Nothing takes a backup.

## Individual contributions

This is a one-person project. The GitHub account on the issues and on the merges is `atakanileri`.

### Member

[Name Surname]

### Responsibilities

I am the only member, so the requirements, the prototype, the drafts, the tag approval, the Render deploy, the tests, and this report are all mine. Issues and pull requests below are the record.

### Main contributions

- Milestone 1 documents, in my own commits: stakeholders, user stories, the SRS, and the mockup (`f36633d`, `65c9540`, `5660850`, `1027dcd`, `3a87b78`).
- Issues for the prototype and the MVP, opened by `atakanileri`: [#5](https://github.com/atakanileri/SWE573/issues/5) through [#18](https://github.com/atakanileri/SWE573/issues/18), plus the final-report issue [#19](https://github.com/atakanileri/SWE573/issues/19).
- [Pull request #7](https://github.com/atakanileri/SWE573/pull/7), the first running prototype and the Render blueprint. Issues #5, #6, and #8 through #13 are closed. #14 and #15 were closed by the two pull requests below.
- [Pull request #20](https://github.com/atakanileri/SWE573/pull/20), drafts. Closes #14.
- [Pull request #21](https://github.com/atakanileri/SWE573/pull/21), tag and category approval. Closes #15.
- This documentation pull request for Milestone 2. It does not change application code, and it does not close issues.
- Report review, issue #16, merged in [pull request #22](https://github.com/atakanileri/SWE573/pull/22) (`0f88b3c`, feature commit `46f2bbf`). The status table assumes the live site is updated to that commit before the tag. The routes are listed in the summary. The GitHub issue was still open when I looked.

The implementation commits after Milestone 1 are authored by Cursor Agent. What I used the tool for, and how I checked it, is in `AI_USAGE.md` and in the short summary further down.

### API contributions

The route I would walk through in the demo is `POST /api/crafts`. It is the one with the rules: the caller has to be logged in, a published post needs a title, description, one official category, at least one official tag, dimensions, colors, tools, backstory, and a location, and a draft only needs a title. The check is `check_rules` in [`backend/app/routers/crafts.py`](https://github.com/atakanileri/SWE573/blob/main/backend/app/routers/crafts.py#L56). Official names come from the `vocabulary` table. A pending name is rejected. If a PUT tries to publish a draft and the check fails, the handler returns 422 and does not write, so the draft stays as it was.

Context: this is the customer-facing "share a craft" call. The page's Publish button uses it. Drafts reuse `status` on the same row because `create_all` will not add a column on the live Postgres database. ADR 005.

The call and the response below are from a local run on 30 November 2026. The token will not work on Render. The same route is on the live Swagger page.

Request:

```http
POST /api/crafts
Authorization: Bearer 7Jcd842KNRWYgNmGtLSjXllim2fFj6vybgtwtVU5erY
Content-Type: application/json

{
  "title": "Hand-woven wool kilim",
  "description": "Flat-woven wool kilim made on a vertical loom.",
  "image_url": "",
  "category": "Textiles",
  "tags": ["wool", "natural-dye"],
  "dimensions": "120 cm × 180 cm",
  "colors": "Madder red, indigo, natural",
  "tools": "Vertical loom, wooden beater comb",
  "backstory": "Woven in a Yörük village. The pattern is passed down in the family.",
  "note": "The eli belinde motif stands for motherhood and fertility.",
  "location_text": "Toros, Mersin",
  "latitude": 36.8,
  "longitude": 34.0,
  "status": "published"
}
```

Response `201`:

```json
{
  "id": 17,
  "title": "Hand-woven wool kilim",
  "description": "Flat-woven wool kilim made on a vertical loom.",
  "image_url": "",
  "category": "Textiles",
  "tags": ["wool", "natural-dye"],
  "dimensions": "120 cm × 180 cm",
  "colors": "Madder red, indigo, natural",
  "tools": "Vertical loom, wooden beater comb",
  "backstory": "Woven in a Yörük village. The pattern is passed down in the family.",
  "note": "The eli belinde motif stands for motherhood and fertility.",
  "location_text": "Toros, Mersin",
  "latitude": 36.8,
  "longitude": 34.0,
  "status": "published",
  "card_height": 240,
  "author_name": "Atakan İ.",
  "owner": true,
  "favorited": false,
  "created_at": "2026-11-30T09:07:00.476776"
}
```

The same call with an empty location came back `422` and `{"detail": ["A location is required to publish."]}`. That is the FR-07 check. Tests: `test_publish_requires_location_and_real_tags` and `test_publishing_checks_the_required_fields`.

Two more examples, login and a tag proposal, are in the API examples section below. A fourth example, filing a report and hiding the kilim, is in [docs/api-examples.md](https://github.com/atakanileri/SWE573/blob/cursor/m2-mvp-docs-4249/docs/api-examples.md). That one was captured from commit `46f2bbf`. The same three login, craft, and proposal examples are in that file as well.

### Code-related significant issues

1. **`create_all` does not add columns on the live database.** SQLAlchemy creates a missing table and leaves an existing table alone. Render Postgres already had `users` and `crafts`. A `role` column on `users` would have been missing in production. Drafts therefore use the `status` column that was already there (pull request #20, commits `8cc9a46` and `458c1f0`, ADR 005). Tags and the admin flag are new tables, `vocabulary` and `admins` (pull request #21, commit `ca0c72e`, ADR 008). `database.py` states this at the top.

2. **Postgres would not cast JSON tags to `VARCHAR`.** Search used a cast that SQLite accepted and Postgres rejected. It is `TEXT` now, in `backend/app/routers/crafts.py`, commit `9d40763` (pull request #7). ADR 007 mentions that line.

3. **Email verification is a stub, on purpose, and it leaves FR-01 unmet.** There is no SMTP account in this repo. Register sets `email_verified` and the response says so. ADR 003, pull request #7, commit `35a5927`. I would rather have the gap written down than a button that pretends to send mail.

4. **The same `create_all` limit shows up again for reports.** `reports` already exists on Render, so a status column on that table would not appear. `crafts.status` already exists. Issue #16 (commit `46f2bbf`, ADR 009) hides a post by setting `status` to `hidden`, and it deletes the report row when the admin is done with it. A unique constraint on `(reporter_id, craft_id)` is in the model for a new database. `create_all` will not add it to the table that is already deployed, so the route returns 409 itself.

### Non-code-related significant issues

- The deployed database is the free Render Postgres plan. ADR 007: it expires 30 days after it was created, it is not backed up, and the free web service sleeps when nobody visits. That is a real risk for a demo if the database ages out. I do not have a second copy of the posts.
- There is no second person on the project. The pull requests were merged by `atakanileri` with no review comment on GitHub. I am treating the ADRs and the tests as the review trail I can point at. See the pull request section.
- Issue #16 is merged in pull request #22. The live site had not picked up the admin routes when I checked immediately afterwards. The status table still marks FR-20 and FR-21 completed, on the assumption that deploy finishes before the tag.

### Pull requests

Created and merged, all by `atakanileri`. GitHub shows no review on them. I did not write down a merge conflict for any of them. The history on `main` is merge commits.

| PR | What | Merged | Merge commit | Reviews | Conflicts |
|---|---|---|---|---|---|
| [#7](https://github.com/atakanileri/SWE573/pull/7) | First prototype, tests, ADRs, Render | 23 Nov 2026 | `b4888ba` | none on GitHub | none recorded |
| [#20](https://github.com/atakanileri/SWE573/pull/20) | Drafts. Closes #14 | 23 Nov 2026 | `4cf3b5c` | none on GitHub | none recorded |
| [#21](https://github.com/atakanileri/SWE573/pull/21) | Tag approval. Closes #15 | 23 Nov 2026 | `f76c988` | none on GitHub | none recorded |
| [#22](https://github.com/atakanileri/SWE573/pull/22) | Report review. Issue #16 was still open after the merge | 30 Nov 2026 | `0f88b3c` | none on GitHub | none recorded |

Created and not merged: this documentation pull request. It should not be merged as part of writing it, and the body does not close issues.

### Additional information

- Commit `35a5927` is co-authored by `ahesteinternal`. That is the account the coding tool ran under. I did not rewrite history to remove it. Later tool commits are co-authored by `atakanileri`. The full note is `AI_USAGE.md`.
- `/docs` on the running app still says version `0.1.0`. I did not change application code in this milestone's docs. The release name is the tag `milestone-2`.
- The user-test Result column in the test plan is blank until I click through the live site. The reflection in the milestone review is a draft I still have to rewrite.
- Diagrams are linked from the design note, not pasted here: [components](https://github.com/atakanileri/SWE573/blob/cursor/m2-mvp-docs-4249/docs/diagrams/architecture.md), [tables](https://github.com/atakanileri/SWE573/blob/cursor/m2-mvp-docs-4249/docs/diagrams/data-model.md).

## API examples

Three calls, covering the user, a craft, and a proposal. Copied from a local run on 30 November 2026. Full notes are in [docs/api-examples.md](https://github.com/atakanileri/SWE573/blob/cursor/m2-mvp-docs-4249/docs/api-examples.md). The craft call is also the one in API contributions above.

### Login (`POST /api/auth/login`)

```http
POST /api/auth/login
Content-Type: application/json

{"email": "atakan@example.com", "password": "password"}
```

`200`:

```json
{
  "token": "7Jcd842KNRWYgNmGtLSjXllim2fFj6vybgtwtVU5erY",
  "user": {
    "id": 1,
    "email": "atakan@example.com",
    "display_name": "Atakan İ.",
    "is_admin": true
  },
  "note": null
}
```

### Create a craft (`POST /api/crafts`)

Request and `201` response are in the API contributions section above. Empty location on that same body returned `422` with `"A location is required to publish."`

### Propose a tag (`POST /api/proposals`)

Sent as a newly registered user (`ayse@example.com`), not as the admin.

```http
POST /api/proposals
Authorization: Bearer <token from register>
Content-Type: application/json

{"kind": "tag", "name": "copper"}
```

`201`:

```json
{
  "id": 13,
  "kind": "tag",
  "name": "copper",
  "status": "pending",
  "proposed_by": "Ayşe",
  "mine": true,
  "created_at": "2026-11-30T09:07:00.506325"
}
```

That user calling approve on the same id got `403`, `"Only an admin can do that."`

## Tests

Unit tests: 39 passed, 1 warning, from `pytest -v` on 30 November 2026 against commit `46f2bbf`, which is on `main` via pull request #22. Transcript: [docs/test-results.txt](https://github.com/atakanileri/SWE573/blob/cursor/m2-mvp-docs-4249/docs/test-results.txt). `main` before that merge was 35 passed. How to run them, what they skip, and the manual script for the live site: [docs/test-plan.md](https://github.com/atakanileri/SWE573/blob/cursor/m2-mvp-docs-4249/docs/test-plan.md).

## AI usage

Cursor's coding agent wrote the implementation commits after Milestone 1. I use the ADRs and the tests as the check, and I did not rewrite git history. The account `ahesteinternal` is on commit `35a5927` as co-author. This report was drafted with the same kind of tool, from the repo and from the runs above. The longer record is [AI_USAGE.md](https://github.com/atakanileri/SWE573/blob/cursor/m2-mvp-docs-4249/AI_USAGE.md).

## Where the other documents are

- SRS, with the Milestone 2 changelog: `docs/requirements.md`
- Design: `docs/design.md`
- Test plan and the pytest transcript: `docs/test-plan.md`, `docs/test-results.txt`
- API examples: `docs/api-examples.md`
- Release notes: `docs/release-notes-0.2.0-beta.md`
- Milestone review (separate submission, 5 December): `reports/milestone_review_m2.md`
