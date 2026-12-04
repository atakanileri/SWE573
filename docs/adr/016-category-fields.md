# ADR 016 — Category-specific fields

Status: accepted (December 2026).

## What I had to decide

Issue #29: when the poster picks a category, the form shows a few extra fields for that category. Textiles has technique, fiber, and motif name. Pottery, Carving, Jewelry, Painting, Embroidery, and Metalwork each have their own three. Most of them are dropdowns. Every dropdown has Other, and Other reveals a short text box. The answers are optional. They must not block publishing. The filled ones show on the post.

ADR 013 already stores size, pattern, and a YouTube link on `craft_details`. ADR 014 stores the pin or the area on `craft_locations`. ADR 015 is left for multipart crafts (issue #27), which also edits the form. This note is 016 so those do not share a number.

The deployed database is Render Postgres. Startup only runs `create_all`. That creates a table that is missing. It does not add a column to `crafts`, and it does not add a column to `craft_details` once that table exists.

## What I picked

A new table, `craft_category_fields`. One row per answer. The columns are `craft_id`, `field_key`, and `value`.

The lists live in `backend/app/category_fields.py`. `GET /api/category-fields` returns them. The page asks for that list when the form opens and draws only the group for the category that is picked. Changing the category updates the form. The JavaScript is `frontend/category-fields.js`, and the markup is its own block under the category picker, not more inputs inside the size section.

A value is either one of the options, or up to 80 characters when the person picked Other. The word "Other" on its own is not stored. An empty answer is not stored. A key that does not belong to that category is a 422. A category with no list, such as Baskets, accepts no extra answers. Leaving `category_fields` empty is valid on a draft and on a published post.

Saving replaces the rows for that craft. Switching from Textiles to Pottery removes the textile answers. The check runs before the write, so a rejected publish leaves the saved answers as they were.

Metalwork is in the list. It is not in the starter categories. The fields show up when an admin has added the name and the person picks it. The name has to be exactly `Metalwork`.

Deleting a post deletes these rows too, in the author's delete and in the admin delete. Otherwise the foreign key would stop the delete.

## Why

This is the same reason as `craft_details` and `craft_locations`. A new column would exist in a fresh SQLite file and be missing on Render. A new table is what `create_all` will actually add.

I did not add the columns to `craft_details`. That table is the size, the pattern, and the video. Once it is on Render, `create_all` will not add a column to it either. A second table keeps the two features apart, and it keeps the form change in its own file so the multipart work can edit the form beside it.

The response carries the label as well as the key, so the post page can print "Fiber" and "Wool" without a second copy of the list.

## What else I thought about

One JSON object on `craft_details`. That is a new column on a table this project just added. I would rather not depend on that column being there.

Requiring the extra fields before publish. The issue says they are optional. A kilim can be published with the fiber left blank.

Showing every category's fields at once and hiding them with CSS. The person would still be able to submit a pottery answer on a textile post. Drawing only the picked category makes the rule obvious.

## What I might regret

The option lists are short and fixed in code. Adding a motif means editing that file. There is no admin screen for the options. The feed loads the answers when it builds each post. The feed is small, so that extra read is fine for now.
