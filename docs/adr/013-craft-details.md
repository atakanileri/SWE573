# ADR 013 — Structured size, pattern, and a YouTube link

Status: accepted (December 2026).

## What I had to decide

Issue #26: the free-text dimensions box should become height, width, depth, and an optional diameter, with the unit chosen from a dropdown. Depth may be empty for a flat piece such as a kilim. The form also needs an optional pattern description and an optional YouTube link. A real youtube.com or youtu.be video is embedded on the post. Anything else is rejected.

The deployed database is Render Postgres. Startup only runs `create_all`. That creates a table that is missing. It does not add a column to `crafts`, and `crafts` is already there. The old `dimensions` text is already filled in for the sample posts.

## What I picked

A new table, `craft_details`, with at most one row per craft.

The columns are `height`, `width`, `depth`, `diameter`, `unit`, `pattern`, and `youtube_url`. The foreign key is `craft_id`, and it is unique. `create_all` creates this table on Render the next time the app starts. I did not add a column to `crafts`.

The old `dimensions` column stays.

- A sample post, and any post saved before this table, has no `craft_details` row. The post page shows the old text.
- A new post writes a short line into that column as well, for example `120 × 180 cm`, `120 × 180 × 2 cm`, or `Ø 30 cm`. Search looks at that line, and at `pattern`.
- Saving a post that still has only the old text, without sending a size, a pattern, or a video, leaves the text alone. Publishing that post still requires the new fields. The check runs before the write, so a rejected publish does not wipe the text.

A published post also needs at least one uploaded photo. That rule is ADR 011. This note is only the size, the pattern, and the video link.

The publish rule for the size is small:

- The unit is one of `cm`, `mm`, `m`, `inch`.
- The post has height and width, or it has a diameter. Either one is enough. Both together is also fine.
- Depth is optional. Empty depth means a flat piece. Zero and negative numbers are rejected, same as the other measurements.
- A draft still only needs a title. If it includes a YouTube link, that link has to be valid. An unknown unit is rejected on a draft too, so a bad value is never stored.

The page embeds `https://www.youtube.com/embed/` plus the video id. The id is checked on the server (11 characters, from a youtube.com, m.youtube.com, or youtu.be link). The raw link is not put in the iframe. Accepted shapes are `/watch?v=`, `/embed/`, `/shorts/`, `/v/`, `/live/`, and a `youtu.be` short link.

The form fields sit in one section, "Size, pattern, and video". A later change that adds parts of a craft, or fields that depend on the category, can add them in that section and as more columns or another table. This table is not those features.

## Why

This is the same reason as the `vocabulary` and `admins` tables. A new column would exist in a fresh SQLite file and be missing on Render. The next query that selected it would fail. A new table does not have that problem.

Keeping the old text column means I do not have to rewrite the sample posts, and search can stay a simple match on `crafts` plus one lookup for the pattern. Deleting the column is not possible with `create_all` anyway.

Putting the unit on the detail row, instead of converting everything to centimetres, keeps the number the person typed. A kilim measured in centimetres and a basket measured in inches are not silently rewritten.

## What else I thought about

New columns on `crafts`, and an `ALTER TABLE` at startup. That would also work on Render. It is a second way of changing the database, next to `create_all`, and I would have to keep the two in step. A table is the way this project already adds fields.

Making diameter require a round category. The category list does not have "round". The person can type a diameter on any post. The rule does not try to guess the shape.

Requiring height, width, and depth on every post. That would block a kilim, which is the case the issue calls out.

Accepting any URL and only hiding the embed when it is not YouTube. An invalid link would still be stored. The issue says an invalid link is rejected.

Parsing the old text (`120 × 180 cm`) into numbers for the sample posts. The formats in the seed are not all the same, and a wrong parse would show a fake size. The old text is shown as text until someone edits the post and enters numbers.

## What I might regret

One row cannot describe a craft made of several parts. That is a later change. It can be another table, one row per part, without a new column on `crafts`. Category-specific fields are the same kind of addition.

The short line in `dimensions` is capped by the column that already exists (`String(120)`). The numbers we allow are well inside that. A pattern is not copied into that line. Search reads `pattern` from `craft_details`.
