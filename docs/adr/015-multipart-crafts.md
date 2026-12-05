# ADR 015 — Multipart crafts

Status: accepted (December 2026).

ADR 013 is the structured size, and ADR 014 is the map. This one is 015. ADR 016 is reserved for category-specific fields, which also edit the craft form, so this change stays in its own section and in `frontend/parts.js`.

## What I had to decide

Issue #27: some crafts have more than one part. The poster should be able to add those parts on the form. Each part has its own name, material, color, and a short detail. The parts show on the post page. A craft with no extra parts still publishes as it does today.

The deployed database is Render Postgres. Startup only runs `create_all`. That creates a table that is missing. It does not add a column to `crafts`. ADR 013 already said one `craft_details` row cannot describe several parts, and that the later change could be another table.

## What I picked

A new table, `craft_parts`. One row is one part.

The columns are `craft_id`, `position`, `name`, `material`, `color`, and `details`. `position` 0 is the first part the poster typed. The page shows that order. `create_all` creates this table on Render the next time the app starts. I did not add a column to `crafts`, and I did not add columns to `craft_details`.

The parts travel on the craft itself, as `parts` on `POST /api/crafts` and `PUT /api/crafts/{id}`. The same list comes back on `GET`. A save replaces the whole list. Sending `[]`, or leaving `parts` out, means the craft has no extra parts.

A part needs a name. Material, color, and the detail can be empty. At most 12 parts. A blank name is 422, and that check happens before the write, so a rejected save does not wipe the parts already stored. Parts are not required to publish. A draft can store them before it has a photo.

Deleting a craft deletes its part rows first, in the author's delete and in the admin delete. Otherwise the foreign key would stop the delete.

The form section is "Parts", under the size section and in its own block. Add a part, fill the four fields, or Remove. The post page lists the parts under Tools. No parts, and that block is absent, so a one-piece craft looks as it did.

## Why

This is the same reason as `craft_details` and `craft_locations`. A new column would exist in a fresh SQLite file and be missing on Render. The next query that selected it would fail. A new table does not have that problem.

Putting the parts on the craft JSON, instead of a second set of routes, matches how the form already saves a post: one body, then replace. Stories and comments are different. Those are written by visitors after publish, so they have their own routes. Parts are the poster's, and they are saved with the post.

Twelve is a cap so a huge list is a 422 instead of a long page. The issue does not ask for more than a short list.

## What else I thought about

A JSON list on `crafts`, or extra columns on `craft_details`. Both need a column `create_all` will not add. ADR 013 left this as another table on purpose.

One route per part (`POST /api/crafts/{id}/parts`). The form would then save the words, then each part, and a failed middle step would leave a half-updated list. Replacing the whole list in the same save as the rest of the post is one step.

Requiring material, color, and the detail before publish. The issue says each part has those fields. It does not say a part blocks publish when one of them is empty. The name is the one that has to be there, so an empty row is not stored.

Showing parts on the browse card. The issue says the post page.

## What I might regret

There is no photo per part, and there is no id in the JSON. Changing one part means sending the list again. That is the same replace the rest of the post already uses. If a later version needs a photo on a part, that can be another table pointing at `craft_parts`, still without a new column on `crafts`.
