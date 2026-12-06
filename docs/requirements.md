# Requirements — Indigenous Crafts & Arts Website

## 1. Introduction

This project is a website where people share and browse indigenous crafts and arts. Each craft post carries its own details: tags, categories, dimensions, colors, tools, a backstory, a location, and any extra text the author wants to add.

The requirements below come from `stakeholders.md`, `userstories.md` and the project issues. Features like following users, notifications or selling crafts are not part of this project.

### Roles

- Viewer: a registered, logged-in user who browses posts.
- Poster: a logged-in user who publishes craft posts. A Poster can do everything a Viewer can. In practice, every registered user can both view and post.
- Admin (called "Developers" in `stakeholders.md`): manages posts, reports, tags and categories, and looks at site traffic.

Priorities use MoSCoW (Must, Should, Could), as in `stakeholders.md`.

## 2. Guest access

Users need an account to see content on the site. This was decided in `stakeholders.md`. Without logging in, a visitor can only see a short landing page and the register, login and password reset pages. Posts, images and locations are only shown to logged-in users. This keeps the craftspeople's content and locations away from anonymous visitors and makes every report traceable to an account.

## 3. Functional requirements

### Account

| ID | Requirement | Priority |
|---|---|---|
| FR-01 | Users can register with an email address and must verify it before logging in. | Must |
| FR-30 | A new account stays unverified until the person opens a one-time link sent to their email. The link expires after 24 hours. Login is refused until then. Another email can be requested at most once a minute. An account with no verification row (seeded users, the admin, and anyone who registered before this check) can still log in. | Must |
| FR-02 | Users can log in with their email and password and stay logged in across sessions. | Must |
| FR-03 | Users can log out and reset a forgotten password by email. | Should |
| FR-04 | Pages with content are only available to logged-in users. | Must |

### Craft posts

| ID | Requirement | Priority |
|---|---|---|
| FR-05 | Posters can create a craft post using a "New Craft" button. | Must |
| FR-06 | A post includes a title, description, tags, categories, dimensions, colors, tools, backstory and location. Custom text is optional. | Must |
| FR-07 | A post can't be published without a location. | Must |
| FR-08 | Posters can preview a post before publishing it. | Should |
| FR-09 | Posters can see a list of their own posts and drafts. | Should |
| FR-10 | Posters can edit or delete their own posts. | Should |
| FR-23 | Posters must add at least one photo of the craft before publishing. | Must |
| FR-27 | A published post records size as height and width, or a diameter, with a unit chosen from cm, mm, m, and inch. Depth may be empty. A pattern description and a YouTube link are optional. A YouTube link must be a youtube.com or youtu.be video, and a valid one is shown on the post. | Must |
| FR-28 | A poster can list the parts of a craft. Each part has a name, a material, a color, and a short detail. Parts are optional. A craft with no parts still publishes, and the parts are shown on the post page. | Should |
| FR-29 | When a poster picks a category, the form shows a few extra fields for that category (for example technique, fiber, and motif name on Textiles). The fields are optional and do not block publishing. Filled values are shown on the post. | Should |
| FR-31 | On New Craft and on Edit, a poster can open a color picker next to Colors and add the chosen color. It is saved in the existing colors text as a readable name and a hex (for example clay #c2755a). Typed names still work. Each added color is a chip that can be removed. The post shows a swatch when the stored text has a hex or a known color name. Older plain-text colors still display. | Should |

### Drafts

| ID | Requirement | Priority |
|---|---|---|
| FR-11 | Posters can save a post as a draft and publish it later. | Could |
| FR-12 | Only the author can see a draft. Drafts can't be shared. | Must (if drafts are built) |

### Browsing and search

| ID | Requirement | Priority |
|---|---|---|
| FR-13 | Logged-in users can browse a list of published posts and open a post to see all its details. | Must |
| FR-14 | Users can search posts and filter them by tag or category. | Should |
| FR-15 | A post's location is shown on a map on its page. | Should |

### Tags and categories

| ID | Requirement | Priority |
|---|---|---|
| FR-16 | Posters can pick tags and categories from the official list. | Must |
| FR-17 | Users can propose new tags and categories. These stay pending until an admin approves them. | Could |
| FR-18 | Admins can add and manage official tags and categories, and approve or reject proposals. | Must |

### Social

| ID | Requirement | Priority |
|---|---|---|
| FR-19 | Users can like or favorite posts. | Could |
| FR-24 | On a published post, logged-in users can add a story: their own experience with the same craft or a similar one. Stories are a flat list. They are not the author's backstory, and they have no replies. | Should |
| FR-25 | On a published post, logged-in users can add a comment. Comments are a separate flat list from stories, with no replies. | Should |
| FR-26 | The person who wrote a story or a comment can delete it. An admin can delete any story or comment. | Should |

### Reporting and moderation

| ID | Requirement | Priority |
|---|---|---|
| FR-20 | Users can report a post with a "Report" button and explain the problem in writing. | Must |
| FR-21 | Admins can review reports and hide, restore, edit or delete any post. | Must |

### Admin

| ID | Requirement | Priority |
|---|---|---|
| FR-22 | Admins can see basic traffic numbers, such as visits, new users and new posts. | Must |

## 4. Non-functional requirements

| ID | Requirement | Priority |
|---|---|---|
| NFR-01 | Passwords are stored hashed, the site runs over HTTPS, and user input is validated on the server. | Must |
| NFR-02 | Every action checks the user's role and ownership. For example, only admins can open the admin pages, and only the author can edit their own post. | Must |
| NFR-03 | Email addresses are not shown to other users, and drafts are never visible to anyone but their author. | Must |
| NFR-04 | The site works on both phones and desktop browsers. | Must |
| NFR-05 | The site follows basic accessibility practices: images have alt text, colors have readable contrast, form fields have labels, and the site can be used with a keyboard. | Should |
| NFR-06 | Pages load quickly under normal use, and large images are resized before they are shown. | Should |
| NFR-07 | The code has automated tests and a README that explains how to set up, run and test the project. | Must |
| NFR-08 | The project can be run with Docker, and the database is backed up regularly. | Should |

## 5. Assumptions

- Every registered user is both a Viewer and a Poster. Admin accounts are set up separately.
- "Administrate posts" means hiding, restoring, editing and deleting posts.

## 6. Open questions

These are still open. Decisions made for the MVP are in the changelog below.

- What exactly should "traffic/analytics" include? Decided for issue #17. See the changelog: visits, new users, and new published posts, each as a total plus the last 7 days and the last 30 days, and one count per UTC day for the graph.
- Should the map show the exact location, or a rough area? Decided in December 2026, below. Issue #18.

## 7. Changelog since Milestone 1

The tables above are the Milestone 1 requirements, including the photo rule (FR-23), which was added while the requirements were being written. They have not been rewritten so that a missing feature disappears from the list. What each one actually does in the running site is in `reports/m2_ileri.md`.

Two questions from the Milestone 1 list are decided:

- The stack is Python and FastAPI, a plain HTML page, SQLite on a local machine and in Docker Compose, and Postgres on the deployed site. Issues #5 and #6 are closed. The notes are `docs/adr/001-stack.md`, `docs/adr/002-database.md`, and `docs/adr/007-deploy.md`. Django was considered. The prototype stayed with FastAPI because the API and the `/docs` page were the point of the first version (ADR 001).
- User-proposed tags and categories need an admin to approve them. The stakeholder notes said they "may" need approval. That is the rule now. Issue #15, `docs/adr/008-tag-approval.md`.

FR-23 is still a Must, and it is now implemented (issue #25, ADR 011). Publishing requires at least one uploaded photo. A draft may have none. A post holds at most seven, each jpeg, png, or webp and at most 2 MB. The bytes are in the `craft_images` table, not on the web server's disk. `image_url` remains an optional link and is only shown when the post has no upload. The requirement text above is unchanged.

Report review (FR-20 and FR-21) did not change the wording here either. The implementation reuses `crafts.status` (`hidden`) and deletes a report row when it is resolved, because `create_all` will not add a column on the live database. That decision is ADR 009, merged in pull request #22.

Stories and comments (FR-24, FR-25, FR-26) are issue #28. They are two new tables, `craft_stories` and `craft_comments`, because `create_all` creates a missing table and does not add a column. The author's backstory stays the required field on the craft (FR-06). A story is a logged-in user's own experience with the same or a similar craft, and the post's author can add one too. Comments are a second list. Neither list has replies. ADR 012 records that. Photos are ADR 011.

The map question from the list above is decided (issue #18, ADR 014):

- FR-07 is unchanged. A post still cannot be published without a place name (`location_text`). A pin or an area is optional. The server still rejects a publish when that name is empty. Publishing also needs at least one photo (FR-23) and a size (FR-27).
- FR-15 is implemented. The craft form and the post page show a Leaflet map with OpenStreetMap tiles. The author chooses an exact pin or an area of 1 to 50 km. Other people see the pin, or only the circle when the author chose an area. The home page stays a card grid. The choice is a row in a new `craft_locations` table. `create_all` creates that table. It would not have added a column to `crafts` on the database that is already running.

FR-27 is the structured size from issue #26. FR-24, FR-25, and FR-26 are already stories and comments, so this one is the next number. Height and width, or a diameter, plus a unit (`cm`, `mm`, `m`, or `inch`) are required to publish, and so is a photo (FR-23). Depth may be left empty, which is how a flat piece such as a kilim is published. Zero is not treated as "empty". An optional pattern description is stored and shown. An optional YouTube link is stored only when it is a youtube.com or youtu.be video link, and the post page embeds that video. These values are a new `craft_details` table, one row per post, because `create_all` will not add columns to the existing `crafts` table. The old `dimensions` text column stays. New posts also write a short line there (for example `120 × 180 cm`) so search and older posts still have a text size. The note is `docs/adr/013-craft-details.md`.

FR-28 is issue #27. A poster can add and remove parts on the form. Each part has a name, a material, a color, and a short detail. The list is shown on the post page. A craft with no parts still publishes, and parts are not required. The rows are a new `craft_parts` table, because `create_all` creates a missing table and does not add a column. The note is `docs/adr/015-multipart-crafts.md`.

FR-29 is issue #29. Picking Textiles, Pottery, Carving, Jewelry, Painting, Embroidery, or Metalwork shows three optional fields for that category. Each one is a dropdown, and Other reveals a short text box. Empty answers do not block publishing. The filled ones are shown on the post. They are rows in a new `craft_category_fields` table, not columns on `crafts` or on `craft_details`. Metalwork is in the field list. It is not a starter category. The fields appear once that name is official and the person picks it. The note is `docs/adr/016-category-fields.md`.

FR-30 is the email check that FR-01 asked for. Register creates the account as unverified and sends a one-time link that expires in 24 hours. Opening the link marks the account verified. Login is refused until then. Resend is at most once a minute, and it replaces the previous link. The state is a new `email_verifications` table, because `create_all` will not add a column to `users`. An account with no row in that table is treated as verified, so seeded users, the admin, and anyone who registered before this change can still log in. If `SMTP_HOST` is unset, the link is written to the log instead of being sent. The note is `docs/adr/017-email-verification.md`. Password reset (the other half of FR-03) is still not built.

FR-31 is the color picker on the craft form. The Colors box stays the existing `crafts.colors` text (200 characters). `create_all` will not add a column, and this change does not add one. Pick a color opens a wheel on the page. A color is written only when Add is pressed: the nearest name from a short list, then the hex, in that same field, separated by commas, the way typed colors already are. Typing a name by hand still works. A chip can be removed. Search looks at `crafts.colors`, so a search for the name or the hex finds a published post. The post page draws a swatch when a color is a hex or one of those names. A value it does not recognise, including older posts, is shown as text. Publishing still requires the field to be non-empty, and still requires a photo and a size. The note is `docs/adr/018-color-picker.md`.

### FR-22 status

Implemented. An admin opens **Traffic** in the account menu and sees three numbers: visits, new users, and new published posts. Each number is a total, the last 7 days, and the last 30 days. The same page draws those three counts per UTC day for the last 30 dates, including days that are zero.

A visit is one row in the new `visits` table: a short page name and a timestamp. No IP address and no user id are stored. `POST /api/visits` writes that row and does not need a login, because the landing page counts too. `create_all` creates the table on the database that is already running. The old demo counter routes (`GET /api/counter` and `POST /api/counter`) were removed. They were a different table and were not these numbers. The table is left in place on a database that already has it.

A new user is a row in `users`, by `created_at`. A new post is a `crafts` row whose status is `published`, also by `created_at`. Drafts and hidden posts are left out. There is no `published_at` column, because `create_all` would not add one.

`GET /api/admin/analytics` is the only read. The response includes `days`: thirty objects, one per UTC date, oldest first. A missing token is 401. Anyone who is not an admin gets 403, and the menu item stays hidden for them. The graph is an inline SVG in `frontend/app.js`, not a chart library. The note is `docs/adr/010-analytics.md`.
