# ADR 018 — Color picker on the Colors field

Status: accepted (December 2026).

ADR 017 is email verification. This note is 018.

## What I had to decide

FR-31: on New Craft and on Edit, the poster can open a color picker next to the Colors box and add the color they chose. Each added color is a small chip with a swatch, and it can be removed. Typing color names by hand still works. The post page shows a swatch when the stored text allows it. Older posts, which are plain words, still display.

The deployed database is Render Postgres. Startup only runs `create_all`. That creates a table that is missing. It does not add a column to `crafts`. `crafts.colors` is already a string of at most 200 characters. Publishing already requires that string to be non-empty, after a photo and a size.

## What I picked

The same `colors` string. No new column and no new table.

The picker is `<input type="color">`. I did not add a color-wheel library. On macOS Chrome that control opens the system color wheel. Closing the wheel adds the color. The Add color button adds whatever the wheel is showing, which also covers a keyboard user.

The page keeps a short list of names in `frontend/colors.js`. The chosen hex is compared to that list by squared RGB distance. The closest name wins. A tie keeps the earlier name. The box is then updated to that name, a space, and the hex, for example `clay #c2755a`. Several colors are separated by commas, which is how the field was already written (`Madder red, indigo, natural`). If the person had already typed that exact name with no hex, the hex is filled in on that word instead of adding a second chip. The same hex is not added twice. The result has to fit in 200 characters.

The text box stays editable. Chips are drawn from whatever is in the box, split on commas. Removing a chip rewrites the box. Search includes `crafts.colors`, so a search for the name or for the hex finds a published post. It did not look at that column before. Drafts are still excluded from the public search.

On the post, a chip or a detail line draws a swatch only from a `#` plus six hex digits, or from a whole word that is in the name list. The hex is checked before it is put in CSS. A phrase the list does not know, such as `Bright multicolor` or `Birch, reindeer antler`, stays text. The seeded kilim is still `Madder red, indigo, natural`. Those three words are in the list, so they get swatches. The stored string is not rewritten until someone saves the form.

Publishing is unchanged: the colors string must be non-empty, and a photo and a size are still required. An empty publish is 422 and does not overwrite the draft.

## Why

A new column would exist in a fresh SQLite file and be missing on Render. The text column is already there, already required, and already what search can read once the query includes it.

Storing the name keeps a search for "red" or "indigo" meaningful. Storing the hex keeps the swatch equal to the color that was picked, not only the nearest sample. Both fit in the old field, and a person can read the value in the database.

The native control is one element. A canvas wheel would be more code than this change is worth, and it would be harder to explain.

## What else I thought about

A new `craft_colors` table, one row per swatch. `create_all` would create it. The form would have two sources of truth: the old string and the rows. The string is enough.

Storing only the hex. Search for "indigo" would miss it unless I also kept a name.

Storing only the nearest name. The swatch would be the sample, not the color the person picked. A clay that is a little darker would be drawn as the sample clay.

Requiring the picker and rejecting plain words. The seeded posts and anything already typed would fail the next save. Plain words stay valid.

Putting the name list on the server and rewriting the string in `check_rules`. The browser is the only place the wheel exists. The server still stores the string it is given, up to 200 characters, and still demands a non-empty value to publish.

## What I might regret

The name list is short and fixed in `frontend/colors.js`. A color between two names is labelled the closer one. The hex is still stored, so the swatch is the picked color, but the word may not be the one the poster would have typed.

`Bright multicolor` and material phrases do not get a swatch. That is deliberate. Guessing a color from a sentence would be wrong.

Two hundred characters is the old limit. A long list of picked colors stops with a message instead of growing the column. I would rather stop than depend on a wider column that `create_all` will not add.
