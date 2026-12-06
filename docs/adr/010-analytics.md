# ADR 010 — Admin traffic numbers

Status: accepted (December 2026).

## What I had to decide

Issue #17, FR-22: an admin should see a few basic numbers, such as visits, new users, and new posts. Only an admin can open that page.

The prototype used to have a `counter` table and an orange button. That number went up when someone clicked the button. It was not traffic. The requirements left open what "traffic" should include. The button and the `/api/counter` routes were removed in December 2026. The table was not dropped.

The deployed site is Render Postgres. Startup only runs `create_all`. A new table is created. A new column on `users` or `crafts` is not.

## What I picked

Three numbers, each as a total, the last 7 days, and the last 30 days.

- Visits. One row in a new `visits` table per page view: a short page name (`browse`, `landing`, `post`, and a few others) and `created_at`. No IP address, no user id, and no search text. `POST /api/visits` is open, because the landing page is shown before login. A path that is not on the short list is stored as `page`.
- New users. Rows in `users`, counted by `created_at`. That column was already there.
- New published posts. Rows in `crafts` whose `status` is `published`, counted by `created_at`. Drafts and hidden posts are left out. There is no `published_at` column, and `create_all` would not add one, so a draft that is published later is dated from when the row was created.

`GET /api/admin/analytics` checks the `admins` table, the same check as reports and tag approval. A missing token is 401. Anyone else is 403. The account menu shows **Traffic** only when `is_admin` is true. The page has a summary table and a graph.

The graph is the last 30 UTC dates, oldest first, ending today. Each date is one point, including a date where every count is zero, so the line does not skip a quiet day. The three lines are visits, new users, and new published posts. The same admin check covers this list: it is a field on the same response, not a second route.

The lines are an inline SVG drawn in `frontend/app.js`. The x position is the day index. The y position is the count divided by the tallest count. A legend under the graph names the three strokes (solid, dashed, dotted). There is no chart library and no script loaded from a CDN.

The strokes use the Weft Museum variables already on the page. Visits are clay (`--clay`, the same colour as the summary bars). New users are sage (`--sage`). New published posts are walnut (`--walnut`). The legend reads those same variables, so the chart and the table stay one palette.

Nothing in this feature reads `counter`. The routes that used to do that are gone.

## Why

This answers the open question with the three numbers the issue names, plus the two windows a person can explain without a chart. A new table is the same rule as `admins` and `vocabulary`: `create_all` will create `visits` on Render.

Leaving out the IP address and the user id means the table cannot be used to follow one person around. The page name is enough to say that a view happened.

Counting in Python, after loading the timestamps, avoids a SQLite-versus-Postgres datetime mismatch. The tables on this site stay small.

## What else I thought about

Reusing `counter`. It is one integer with no time, so it cannot answer "last 7 days", and it only moved when the demo button was clicked. The issue asks for visits, not that button. Those routes were removed later. The table is still not used.

Storing the IP, or a hash of it, to count unique visitors. The requirement says "visits", and a hash is still a tracking id. One row per page view is simpler to defend.

A `published_at` column so a draft counts from the day it goes live. That column would be missing on the live `crafts` table. `created_at` plus `status == published` is the count that works on both databases.

Chart.js from a CDN. That would draw the lines for me. I would then have to explain someone else's API, what happens when the CDN is down, and why the page asks another site for a script. The data is thirty numbers. Mapping a day to an x coordinate and a count to a y coordinate is short enough to read aloud from `drawTrafficChart`. The summary table is still there for the totals.

## What I might regret

A visit is whatever the page posts. Someone can call `POST /api/visits` in a loop and inflate the number. There is no rate limit. The row still has no identity, so the inflation is a count, not a profile of a person.

A draft's `created_at` does not move when it is published, so "new posts" in the last 7 days can miss a draft that was started earlier and published today. Adding `published_at` needs a new table or a database that can alter `crafts`.
