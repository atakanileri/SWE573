# ADR 010 — Craft photos in Postgres

Status: accepted (December 2026).

## What I had to decide

Issue #25 is FR-23. A poster adds photos by dragging them onto the form or by picking files. Publishing needs at least one. A post can have up to seven. Each one is jpeg, png, or webp, and about 2 MB. The photos have to still be there after a redeploy.

The live site is Render. The web service's disk is wiped on redeploy. Startup only runs `create_all`. That creates a table that is missing. It does not add a column to `crafts`, and `crafts` is already in the database. `crafts.image_url` is already a column. Older posts use it, or leave it empty and the page shows the grey placeholder.

## What I picked

A new table, `craft_images`. One row per photo. The bytes are in the row (`BYTEA` on Postgres, a BLOB when the tests use SQLite). `position` 0 is the cover. Nothing is written to disk.

The routes, all behind the same login as the rest of the craft API:

- `POST /api/crafts/{id}/images` uploads one file (multipart).
- `GET /api/crafts/{id}/images/{image_id}` returns the bytes.
- `DELETE /api/crafts/{id}/images/{image_id}` removes one.
- `PUT /api/crafts/{id}/images/order` takes every id, and the first one becomes the cover.

A draft may have no photos. `status=published` is rejected unless that craft already has at least one row. The page saves the text first, uploads, then publishes. `api()` in `app.js` still sends JSON only. `apiUpload` is the small multipart path.

The type check looks at the file signature, not the filename or the browser's Content-Type. JPEG starts with `FF D8 FF`, PNG with the PNG signature, WebP with `RIFF` and `WEBP`. A file over 2 MiB is rejected while it is being read. An eighth photo is a 422.

`image_url` stays. If a post has no rows in `craft_images`, the card and the post page show that link, or the grey placeholder. A link does not count as the photo FR-23 requires.

The grid card shows the cover. The post page shows every photo. The round lens is a `mousemove` handler on the form thumbnails and on that gallery. It draws the same crop as the photo, at 2.5×, following the cursor.

An `img` tag cannot set `Authorization`. The page fetches the photo with the bearer token and shows a blob URL. The route still requires a login. Someone else's draft photo is a 404, the same as the draft itself.

## Why

A new table is the change `create_all` will actually apply on the database that is already running. A new column on `crafts` would show up in a fresh SQLite file and be missing on Render.

The disk is the wrong place. The photos would vanish on the next deploy, which is the failure this issue is about. Postgres keeps the rows. Seven photos at 2 MB is 14 MB. That is small enough to keep in the database for this site. I did not add an object store, and I did not add an image library. The signature check rejects a text file renamed to `.jpg`. It does not fully decode the picture.

The page uploads after the row exists because the photo check counts rows, and the files are not part of the JSON body. One file per request means one bad file does not throw away the others, and the 2 MB check stays obvious.

## What else I thought about

Saving files under `frontend/uploads`, or on the Render disk. They disappear when the service is replaced.

A JSON list of paths on `crafts`. That is a new column, so `create_all` would not add it.

Treating `image_url` as the required photo. A publish could then go through with no upload. That is the gap FR-23 is. The column stays only so an older post still has something to show.

Putting the login token in the image query string so an `img` tag can load it. A blob URL keeps the token out of the address, the history, and the server logs.

Resizing before save (NFR-06). That is a different requirement. The 2 MB cap is the limit here.

## What I might regret

The bytes live in Postgres, so a database dump is also the photos, and a large dump is heavier. If the site ever holds hundreds of posts, an object store is the next step, as a new table of keys rather than a new column. The signature check accepts a file that starts with the right bytes and is garbage afterwards. The browser then shows a broken image. A real decode would mean an image library I did not want for this. Removing a photo is immediate. There is no undo. The lens follows a cursor, so it does not do anything under a finger on a phone. The requirement is the hover.
