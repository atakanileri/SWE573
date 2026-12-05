# API examples

Three flows against the live site, written as curl so they can be copied. I checked the paths and the JSON names against the routers and `backend/app/schemas.py`, and against `/docs` on the deployed host. The same pages are at <https://indigenous-crafts-69l9.onrender.com/docs>.

Test credentials: see Moodle submission. They are not copied here. Replace `EMAIL_FROM_MOODLE` and `PASSWORD_FROM_MOODLE` before you run the login. Ids and the token come back from the calls, so the later commands use `$TOKEN` and `$CRAFT_ID`.

The first request can sit there for a bit if the free Render service is asleep. A 200 after that wait is normal.

```bash
export BASE=https://indigenous-crafts-69l9.onrender.com
```

## 1. Draft, photo, size, parts, category answers, then an area

This is the order the page uses. A brand-new publish with no photo is rejected, so the post is saved as a draft, a photo is uploaded, and then the full body is sent with `"status": "published"`. Parts and the category answers are optional. An area is the map choice from ADR 014. Search afterwards is the normal text search: there is no "within N km" query.

### Log in

```bash
curl -sS -X POST "$BASE/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"EMAIL_FROM_MOODLE","password":"PASSWORD_FROM_MOODLE"}' \
  -w "\nHTTP %{http_code}\n"
```

Expect `200`. The JSON has `token`, and `user` with `id`, `email`, `display_name`, and `is_admin`. On login, `note` is null. This account already exists, so it has no `email_verifications` row and can log in. A brand-new registration cannot, until the link in the next section is opened. Copy the token:

```bash
export TOKEN=paste-the-token-here
```

Later calls send `Authorization: Bearer $TOKEN`. The class account is the admin, so `is_admin` is true. A wrong password is `401`.

### Save a draft

A draft only needs a title. It stays out of the feed and out of search.

```bash
curl -sS -X POST "$BASE/api/crafts" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Bordered Toros kilim","status":"draft"}' \
  -w "\nHTTP %{http_code}\n"
```

Expect `201`. `status` is `draft`, `owner` is true, `parts` is `[]`, and `category_fields` is `[]`. Copy the id:

```bash
export CRAFT_ID=paste-the-id-here
```

Another account that asks for this id gets `404`, the same answer as a missing post.

### Upload one photo

The file field is `file`. The route looks at the bytes, so a text file renamed to `.png` is rejected. Any jpeg, png, or webp under 2 MB is fine. This writes a real 1×1 png so the example can be pasted on its own:

```bash
python3 -c "open('cover.png','wb').write(bytes.fromhex('89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de0000000c49444154789c63f8cfc0000003010100c9fe92ef0000000049454e44ae426082'))"

curl -sS -X POST "$BASE/api/crafts/$CRAFT_ID/images" \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@cover.png;type=image/png" \
  -w "\nHTTP %{http_code}\n"
```

Expect `201`. `content_type` is `image/png`, `position` is `0`, and `url` is `/api/crafts/$CRAFT_ID/images/<image id>`. That first photo is the cover. A bad file is `422` with "Photos must be jpeg, png, or webp."

### Look up the category dropdowns

```bash
curl -sS "$BASE/api/category-fields" \
  -H "Authorization: Bearer $TOKEN" \
  -w "\nHTTP %{http_code}\n"
```

Expect `200`. The body is an object keyed by category. `Textiles` has `technique`, `fiber`, and `motif_name`. Each list of `options` ends with `Other`. `Metalwork` is in this response too. It can be picked on a post only after that name is an official category.

### Publish

The PUT sends the whole post again. Height and width (or a diameter) and a unit are required, along with the usual text fields and a place name. `camel hair` is not one of the fiber options, so it is stored as the text from Other. The word `Other` on its own would be dropped. The two parts are saved in the order they are sent. The map mode is `area`, with a center and a radius from 1 to 50.

```bash
curl -sS -X PUT "$BASE/api/crafts/$CRAFT_ID" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -w "\nHTTP %{http_code}\n" \
  -d @- <<'JSON'
{
  "title": "Bordered Toros kilim",
  "description": "Flat-woven wool kilim with a wide border, made on a vertical loom.",
  "image_url": "",
  "category": "Textiles",
  "category_fields": {
    "technique": "Kilim weaving",
    "fiber": "camel hair",
    "motif_name": "Eli belinde"
  },
  "tags": ["wool", "natural-dye"],
  "height": 140,
  "width": 90,
  "depth": null,
  "diameter": null,
  "unit": "cm",
  "pattern": "green field with yellow and blue crosses",
  "youtube_url": "https://www.youtube.com/watch?v=abcdeFGHI_1",
  "colors": "madder red, indigo, natural",
  "tools": "vertical loom, wooden beater",
  "backstory": "The border is woven first. The field pattern is the one the family uses.",
  "note": "Depth is empty because the kilim is flat.",
  "location_text": "Toros, Mersin",
  "latitude": 36.8,
  "longitude": 34.0,
  "location_mode": "area",
  "radius_km": 12,
  "parts": [
    {"name": "Border", "material": "wool", "color": "madder red", "details": "The outer band."},
    {"name": "Field", "material": "wool", "color": "indigo", "details": "The center, with the crosses."}
  ],
  "status": "published"
}
JSON
```

Expect `200`. Things worth checking in the body:

- `status` is `published`, and `dimensions` is a short line built from the numbers, `140 × 90 cm`.
- `height` is 140, `width` is 90, `depth` is null, `unit` is `cm`, and `youtube_id` is `abcdeFGHI_1`.
- `category_fields` comes back as a list, not the object you sent. Each item has `key`, `label`, and `value`. Fiber's value is `camel hair`.
- `parts` is those two objects, in that order. The response does not add an id for a part.
- `location_mode` is `area` and `radius_km` is 12. You are the author, so `latitude` and `longitude` are still 36.8 and 34.0, and `circle_latitude` / `circle_longitude` are that same center.
- `images` has the photo from the upload. Position 0 is the cover.

Skipping the upload and publishing anyway is `422`. `detail` is a list of sentences, and one of them is "At least one photo is required to publish." The draft is left as it was. A key that does not belong to Textiles, such as `clay_type`, is also `422`, and the saved answers stay. A part with a blank name is `422` as well.

### Find it in search

```bash
curl -sS -G "$BASE/api/crafts" \
  -H "Authorization: Bearer $TOKEN" \
  --data-urlencode "q=Bordered Toros" \
  --data-urlencode "category=Textiles" \
  -w "\nHTTP %{http_code}\n"
```

Expect `200` and a list. The new post should be in it. Search looks at the title, the place name, the tags, and the pattern text, among other fields. It does not take a radius. Drafts are left out of this list. `category` has to be an official name, or the call is `400`.

### Read the same post as someone else

Register a second account. Use an email that is not already on the site, and a password of at least 6 characters. Do not commit that password.

```bash
curl -sS -X POST "$BASE/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"email":"a-new-email-you-control@example.com","password":"PASSWORD_YOU_CHOOSE","display_name":"Second Account"}' \
  -w "\nHTTP %{http_code}\n"
```

Expect `201`. The JSON is `email` and `message`. There is no `token`. The account cannot log in yet. An email that is already registered is `409`.

Open the one-time link from the email. It looks like `$BASE/verify-email?token=...` and it expires in 24 hours. On a machine with `SMTP_HOST` unset, the same link is written to the server log instead of being mailed.

```bash
curl -sS "$BASE/verify-email?token=TOKEN_FROM_THE_EMAIL" -w "\nHTTP %{http_code}\n"
```

Expect `200` and a short page that says the email is verified. An expired or already-used token is `400`. Opening the same link twice is `400` the second time.

Then log in as that account. An unverified login is `403`.

```bash
curl -sS -X POST "$BASE/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"a-new-email-you-control@example.com","password":"PASSWORD_YOU_CHOOSE"}' \
  -w "\nHTTP %{http_code}\n"
```

Expect `200` and a `token`. If the message never arrived, `POST /api/auth/resend-verification` with `{"email":"..."}` sends another link, at most once a minute (`429` if you ask again sooner).

```bash
export TOKEN2=paste-the-second-token-here

curl -sS "$BASE/api/crafts/$CRAFT_ID" \
  -H "Authorization: Bearer $TOKEN2" \
  -w "\nHTTP %{http_code}\n"
```

Expect `200`. `owner` is false. `latitude` and `longitude` are null, because this person should not get an exact pin. `location_mode` is still `area`, `radius_km` is 12, and the circle is drawn from `circle_latitude` 36.8 and `circle_longitude` 34.0. The parts and the category answers are still on the post. The author's `backstory` is unchanged. Stories are a different route, in the next section.

## 2. A story and a comment on that post

Stories and comments hang off a published post. A story is the writer's own experience with this craft or a similar one. A comment is a shorter note. They are two lists. Neither one is the backstory, and neither one has replies. Use `$CRAFT_ID` from section 1, and `$TOKEN` from the author login (any logged-in account can write).

### Add a story

```bash
curl -sS -X POST "$BASE/api/crafts/$CRAFT_ID/stories" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"body":"I wove a smaller kilim with the same madder border last winter."}' \
  -w "\nHTTP %{http_code}\n"
```

Expect `201`. The body has `id`, `craft_id`, `body`, `author_name`, `mine` true, and `created_at`. Copy the id if you want to delete it later. Reading the craft again still shows the same `backstory`. The story is not written into that field.

### Add a comment

```bash
curl -sS -X POST "$BASE/api/crafts/$CRAFT_ID/comments" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"body":"The crosses in the field are easy to follow."}' \
  -w "\nHTTP %{http_code}\n"
```

Expect `201`, with the same shape as a story. A comment is a separate row. Copy its id:

```bash
export COMMENT_ID=paste-the-comment-id-here
```

A blank body is `422`. The message is "Write something first."

### List both, newest first

```bash
curl -sS "$BASE/api/crafts/$CRAFT_ID/stories" \
  -H "Authorization: Bearer $TOKEN" \
  -w "\nHTTP %{http_code}\n"

curl -sS "$BASE/api/crafts/$CRAFT_ID/comments" \
  -H "Authorization: Bearer $TOKEN" \
  -w "\nHTTP %{http_code}\n"
```

Expect `200` and a JSON list for each. With one story and one comment, each list has one object. If a second person adds one after yours, theirs is first. When you list as the author of an entry, `mine` is true on that row and false on someone else's.

### Delete your comment

```bash
curl -sS -X DELETE "$BASE/api/crafts/$CRAFT_ID/comments/$COMMENT_ID" \
  -H "Authorization: Bearer $TOKEN" \
  -w "\nHTTP %{http_code}\n"
```

Expect `204` and an empty body. Listing comments again returns `[]`. The story is still there. Deleting someone else's entry is `403` ("You can only delete your own comment."), unless the token is the admin. A missing token is `401` ("You need to log in first."). The same calls on a draft are `400` ("Stories and comments are only on a published post.").

## 3. Record a visit, then read the admin chart data

`POST /api/visits` is open. It writes one page view. It does not store an IP address. `GET /api/admin/analytics` is the numbers behind the Traffic page, including the per-day series the page draws as a chart. The orange counter button is a different route and does not move these numbers.

### Record two page views

No login header.

```bash
curl -sS -X POST "$BASE/api/visits" \
  -H "Content-Type: application/json" \
  -d '{"path":"browse"}' \
  -w "\nHTTP %{http_code}\n"

curl -sS -X POST "$BASE/api/visits" \
  -H "Content-Type: application/json" \
  -d '{"path":"post"}' \
  -w "\nHTTP %{http_code}\n"
```

Expect `204` and an empty body each time. A path the page does not use, for example a sentence from the search box, is still `204`. That row is stored under the name `page`. The response does not echo the name.

### Read the numbers as the admin

Use the class token from section 1 (`$TOKEN`), the one with `is_admin` true.

```bash
curl -sS "$BASE/api/admin/analytics" \
  -H "Authorization: Bearer $TOKEN" \
  -w "\nHTTP %{http_code}\n"
```

Expect `200`. Three blocks, `visits`, `new_users`, and `new_posts`, each with `total`, `last_7_days`, and `last_30_days`. The two visits above are included in `visits`. `new_posts` counts crafts whose status is `published`. A draft is left out. A post you published in section 1 counts, and its date is when the row was first saved, because there is no separate published-at column.

`days` is the series for the chart: the last 30 UTC dates, oldest first. Each item has `date`, `visits`, `new_users`, and `new_posts`. A quiet day is still in the list, with zeros, so the line on the Traffic page does not skip it. The API returns those numbers. The SVG is drawn in the browser.

### The same call as a normal account

`$TOKEN2` is the second account from section 1.

```bash
curl -sS "$BASE/api/admin/analytics" \
  -H "Authorization: Bearer $TOKEN2" \
  -w "\nHTTP %{http_code}\n"
```

Expect `403` and `{"detail":"Only an admin can do that."}`. With no Authorization header the same URL is `401` and `{"detail":"You need to log in first."}`.
