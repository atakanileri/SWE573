# API examples

These three calls were made against a local run of this app on 30 November 2026 (`uvicorn` on SQLite, sample data loaded). They are copied from the responses, not typed from memory. Swagger for the same routes is at `/docs` locally, and on the deployed site at <https://indigenous-crafts-69l9.onrender.com/docs>.

The login token below is from that local database. It does not work on the deployed site. On the deployed site, log in with the same email and password and use the token you get there.

Ids and timestamps will differ on another database. The shapes are what the routes return.

## 1. Auth and the user — `POST /api/auth/login`

The demo account. The user object in the response is the logged-in person, including `is_admin`. A craft response does not include this email.

Request:

```http
POST /api/auth/login
Content-Type: application/json

{
  "email": "atakan@example.com",
  "password": "password"
}
```

Response `200`:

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

Later calls send `Authorization: Bearer <token>`. Register is the same idea (`POST /api/auth/register`) and returns a token too. On register, `note` is filled in, because email verification is stubbed. The note from a local register call was: "Email verification is stubbed in this prototype. The account is marked verified straight away, so you can log in now."

## 2. Crafts — `POST /api/crafts`

This is the publish path. The server checks the official category and tags, and it requires the fields a published post has to have, including a location and a size. The code is `check_rules` in `backend/app/routers/crafts.py`. A draft is the same route with `"status": "draft"`, and then only a title is required.

Size is numbers: height and width, or a diameter, and a unit (`cm`, `mm`, `m`, or `inch`). Depth may be null. The call below was made locally on 4 December 2026. `dimensions` in the response is the short line built from those numbers. `youtube_id` is what the post page embeds.

Request (after login):

```http
POST /api/crafts
Authorization: Bearer <token from POST /api/auth/login>
Content-Type: application/json

{
  "title": "Hand-woven wool kilim",
  "description": "Flat-woven wool kilim made on a vertical loom.",
  "image_url": "",
  "category": "Textiles",
  "tags": ["wool", "natural-dye"],
  "height": 120,
  "width": 180,
  "depth": null,
  "diameter": null,
  "unit": "cm",
  "pattern": "green kilim with yellow and blue crosses",
  "youtube_url": "https://www.youtube.com/watch?v=abcdeFGHI_1",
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
  "dimensions": "120 × 180 cm",
  "height": 120.0,
  "width": 180.0,
  "depth": null,
  "diameter": null,
  "unit": "cm",
  "pattern": "green kilim with yellow and blue crosses",
  "youtube_url": "https://www.youtube.com/watch?v=abcdeFGHI_1",
  "youtube_id": "abcdeFGHI_1",
  "colors": "Madder red, indigo, natural",
  "tools": "Vertical loom, wooden beater comb",
  "backstory": "Woven in a Yörük village. The pattern is passed down in the family.",
  "note": "The eli belinde motif stands for motherhood and fertility.",
  "location_text": "Toros, Mersin",
  "latitude": 36.8,
  "longitude": 34.0,
  "location_mode": "pin",
  "radius_km": null,
  "circle_latitude": null,
  "circle_longitude": null,
  "status": "published",
  "card_height": 240,
  "author_name": "Atakan İ.",
  "owner": true,
  "favorited": false,
  "created_at": "2026-12-04T19:25:05.328581"
}
```

`location_mode`, `radius_km`, `circle_latitude` and `circle_longitude` are the map fields from issue #18. They were not in the 30 November transcript. This request did not send a mode. A post that already has coordinates, and no row in `craft_locations`, comes back as a pin. An area is section 5. Swagger at `/docs` shows the same fields.

The same route with `"youtube_url": "https://vimeo.com/123"` came back `422`:

```json
{
  "detail": [
    {
      "type": "value_error",
      "loc": ["body", "youtube_url"],
      "msg": "Value error, Use a youtube.com or youtu.be video link."
    }
  ]
}
```

A publish with an empty `location_text` (and no latitude or longitude) came back `422`:

```json
{
  "detail": [
    "A location is required to publish."
  ]
}
```

Other missing publish fields are more sentences in that same `detail` list. This JSON is the body of the publish. The page saves a draft first, uploads at least one photo, then sends this with `"status": "published"`. A publish with no photo is 422 (FR-23).

## 3. Proposals — `POST /api/proposals`

Called as a newly registered user, not as the admin. The body is the kind and the name. The row stays `pending`.

Request:

```http
POST /api/proposals
Authorization: Bearer <token from POST /api/auth/register>
Content-Type: application/json

{
  "kind": "tag",
  "name": "copper"
}
```

The register call that produced that token was `ayse@example.com` / `secret123`, display name Ayşe. That token is a second local session, so it is not pasted here. The login example above shows the shape.

Response `201`:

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

That same user calling `POST /api/proposals/13/approve` got `403`:

```json
{
  "detail": "Only an admin can do that."
}
```

The demo account can approve it. An admin who proposes a new name inserts it as `official` immediately, which is a different response (`status` is `official`). That path is covered by `test_admin_adds_a_name_straight_onto_the_list`.

## 4. Reports — `POST /api/crafts/{id}/reports`, then hide

This call was made on 30 November 2026 against commit `46f2bbf` (report review, later merged as pull request #22). A second user, Ayşe (`ayse.report@example.com`), reported the seeded kilim. The admin token was the demo login.

Request:

```http
POST /api/crafts/1/reports
Authorization: Bearer <token from registering Ayşe>
Content-Type: application/json

{
  "reason": "Wrong or misleading information",
  "details": "The size on this kilim looks wrong."
}
```

Response `201`:

```json
{
  "id": 1,
  "craft_id": 1,
  "reason": "Wrong or misleading information",
  "details": "The size on this kilim looks wrong.",
  "created_at": "2026-11-30T09:15:40.125510"
}
```

`GET /api/admin/reports` as the demo account then returned one row. The reporter's email is not in it:

```json
{
  "id": 1,
  "craft_id": 1,
  "craft_title": "Hand-woven Yörük kilim",
  "craft_status": "published",
  "reporter_name": "Ayşe",
  "reason": "Wrong or misleading information",
  "details": "The size on this kilim looks wrong.",
  "created_at": "2026-11-30T09:15:40.125510"
}
```

`POST /api/admin/reports/1/hide` as that admin returned `200`:

```json
{
  "id": 1,
  "title": "Hand-woven Yörük kilim",
  "status": "hidden",
  "author_name": "Atakan İ."
}
```

Hide deletes the open report rows and sets `crafts.status` to `hidden`. Dismiss would have deleted only that report and left the post published. A non-admin calling the admin routes gets 403. Those paths are in `backend/tests/test_reports.py`.

## 5. Pin or area — `POST /api/crafts`

The place name is still required. `location_mode` is optional. `pin` stores the latitude and longitude as an exact point and must not include `radius_km`. `area` needs that point as the center and a `radius_km` from 1 to 50. The shapes below are what the route returns. The checks are in `backend/tests/test_location.py`.

An area, as the author sends it:

```json
{
  "location_text": "Toros, Mersin",
  "latitude": 36.8,
  "longitude": 34.0,
  "location_mode": "area",
  "radius_km": 12
}
```

The author reading that post back gets the center in `latitude` and `longitude`, so Edit can open the same point. They also get `circle_latitude` and `circle_longitude` (the same center) and `radius_km` 12.

Someone else reading it gets:

```json
{
  "location_text": "Toros, Mersin",
  "latitude": null,
  "longitude": null,
  "location_mode": "area",
  "radius_km": 12,
  "circle_latitude": 36.8,
  "circle_longitude": 34.0
}
```

`latitude` and `longitude` are the exact pin, and they are empty here. The page draws the circle from the circle fields and does not drop a marker. The center is still in those circle fields, because a circle has to have one. That limit is ADR 014.

A radius of 0 or 51 is a 422. So is a pin that includes a radius, and an area with no center. An empty `location_text` on a publish is still a 422 even when the pin is set.

## 6. Parts of a craft — `parts` on the craft

Issue #27, FR-28. A craft can list its pieces. The field is `parts`, on `POST /api/crafts` and `PUT /api/crafts/{id}`, and it comes back on `GET`. Leaving it out, or sending `[]`, means the craft has no extra parts and still publishes the same way. Publishing still needs a photo and a size (height and width, or a diameter, with a unit). Parts do not replace that.

Each item:

```json
{
  "name": "Rim",
  "material": "clay",
  "color": "terracotta",
  "details": "The lip of the bowl."
}
```

The name is required. The other three can be empty. At most 12 parts. A save replaces the whole list, in the order sent. A blank name is 422, and that rejection does not wipe parts already stored. The rows are in `craft_parts`, not a new column on `crafts`. ADR 015.

## 7. Category fields — optional on `POST /api/crafts`

Issue #29, FR-29. `category_fields` is an object. The keys are the names from `GET /api/category-fields` for the category on the post. A value is one of the options, or up to 80 characters when the person picked Other. Leaving the object out is fine. A published post does not require these answers. ADR 016.

A textile post can send:

```json
{
  "category": "Textiles",
  "category_fields": {
    "technique": "Kilim weaving",
    "fiber": "camel hair",
    "motif_name": "Eli belinde"
  }
}
```

The response lists only the filled answers, with labels:

```json
{
  "category_fields": [
    {"key": "technique", "label": "Technique", "value": "Kilim weaving"},
    {"key": "fiber", "label": "Fiber", "value": "camel hair"},
    {"key": "motif_name", "label": "Motif name", "value": "Eli belinde"}
  ]
}
```

`fiber` here is not in the dropdown, so it is the text from Other. Sending `"technique": "Other"` stores nothing for that key. A key such as `clay_type` on a Textiles post is a 422. The checks are in `backend/tests/test_category_fields.py`.
