# ADR 012 — Stories and comments

Status: accepted (December 2026).

## What I had to decide

Issue #28: on a published post, a logged-in person can add a story and, separately, a comment. A story is their own experience with the same craft, or a similar one. A comment is an ordinary note. These are not the author's backstory. There are no replies under either one. The person who wrote an entry can delete it. An admin can delete any.

The author's backstory is already a column on `crafts`, and it is required to publish. The deployed database is Render Postgres. Startup only runs `create_all`. That creates a table that is missing. It does not add a column to `crafts`.

## What I picked

Two new tables, `craft_stories` and `craft_comments`.

Each row is `craft_id`, `author_id`, `body`, and `created_at`. There is no parent id. A story cannot be a reply to a story, and a comment cannot be a reply to a comment or to a story.

The routes are their own file, `backend/app/routers/contributions.py`:

- `GET` and `POST /api/crafts/{id}/stories`, `DELETE /api/crafts/{id}/stories/{story_id}`
- `GET` and `POST /api/crafts/{id}/comments`, `DELETE /api/crafts/{id}/comments/{comment_id}`

Both lists are newest first, the same order as the feed. The response has the writer's display name and the date. It does not have their email. `mine` is true when the caller wrote that row, so the page can show Delete. An admin can delete a row even when `mine` is false. Anyone else gets 403.

A story can be up to 2000 characters. A comment can be up to 1000. Empty text, including spaces only, is 422. Only a published post accepts them. A draft is 400. Someone else's draft is still a 404.

The post's author can add a story or a comment. That writes a new row. It does not change `crafts.backstory`.

Deleting a post also deletes its stories and comments, in the author's delete and in the admin delete. Otherwise the foreign key would stop the delete.

The page shows the two lists under the post, only when the post is published. The backstory stays where it was.

## Why

Two tables make the rule obvious: a story and a comment are not the same list, and neither one is the backstory. `create_all` will create both tables on Render. A `stories` column on `crafts`, or one table with a kind I might later wish I had split, is a worse fit. One shared table with a `kind` column would also be created by `create_all`, and it would save a few lines. I would then have to keep explaining why a query filters on kind so the lists do not mix. Two tables do that without a filter.

No parent id is the whole of "no replies". I did not add a column I would have to ignore.

Newest first matches the feed, so I only have one order to defend.

## What else I thought about

Putting the text in the craft JSON, as `stories: []` on `GET /api/crafts/{id}`. The post page would need one request. It would also mix two features into the craft response, and the other work on the post page (the map, the photo, the dimensions) would be editing the same object. Separate routes keep this change in one router and one block on the page.

One story per person. The issue does not say that. A person can add another story later. Comments are the same.

Letting the post's author delete other people's stories. The issue says the writer, and an admin. The author of the post is not an extra moderator.

## What I might regret

There is no edit. A person who wants to fix a sentence deletes the row and writes it again. There is still no screen to appoint a second admin, so "an admin can delete any" means the demo account, same as ADR 008 and ADR 009.
