# API examples

Three calls against this API. Each one changes something. None of them is a plain list or a single GET. Two of them use pieces that landed after the 30 November MVP: photos, a structured size, parts, category answers, a map area, a color stored as a name plus a hex, a story, and email verification.

I checked the paths against the live OpenAPI at <https://indigenous-crafts-69l9.onrender.com/openapi.json> on 6 December 2026. That document has the same paths as this repo. Nothing in it is marked deprecated. The JSON below is what a local run returned that day. The field names match `CraftOut`, `ContributionOut`, and `RegisterOut` on the live document. If you run the calls again, the ids and the timestamps will be different.

Test credentials: see Moodle submission. They are not copied here. Replace `EMAIL_FROM_MOODLE` and `PASSWORD_FROM_MOODLE` in the login. The first request can sit there if the free Render service is asleep.

```bash
export BASE=https://indigenous-crafts-69l9.onrender.com
```

Log in once. Later calls use the token.

```bash
curl -sS -X POST "$BASE/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"EMAIL_FROM_MOODLE","password":"PASSWORD_FROM_MOODLE"}'
```

Expect `200`. Copy `token` from the JSON.

```bash
export TOKEN=paste-the-token-here
```

## 1. Publish a draft with a photo, a size, parts, category answers, a color, and an area

Method and URL: `PUT /api/crafts/{id}`

A published post needs a photo, so this saves a draft, uploads one png, then sends the whole post with `"status": "published"`.

Save the draft. A title is enough.

```bash
curl -sS -X POST "$BASE/api/crafts" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Bordered Toros kilim","status":"draft"}'
```

Expect `201`. Copy `id`.

```bash
export CRAFT_ID=paste-the-id-here
```

Upload one real png. The field name is `file`.

```bash
python3 -c "open('cover.png','wb').write(bytes.fromhex('89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de0000000c49444154789c63f8cfc0000003010100c9fe92ef0000000049454e44ae426082'))"

curl -sS -X POST "$BASE/api/crafts/$CRAFT_ID/images" \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@cover.png;type=image/png"
```

Expect `201`. Then publish. `clay #c2755a` is the string the color picker stores (a name, a space, and the hex). `camel hair` is not in the fiber list, so it is kept as the text from Other. The map mode is `area`.

```bash
curl -sS -X PUT "$BASE/api/crafts/$CRAFT_ID" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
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
  "colors": "clay #c2755a, indigo",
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

Expect `200`. This is the first 20 lines of the body I got back. The nesting is the real pretty-printed JSON. The body went on for 76 lines, so I stopped here.

```json
{
  "id": 17,
  "title": "Bordered Toros kilim",
  "description": "Flat-woven wool kilim with a wide border, made on a vertical loom.",
  "image_url": "",
  "images": [
    {
      "id": 1,
      "position": 0,
      "content_type": "image/png",
      "url": "/api/crafts/17/images/1"
    }
  ],
  "category": "Textiles",
  "category_fields": [
    {
      "key": "technique",
      "label": "Technique",
      "value": "Kilim weaving"
    },
```

Past that cut, the same object has the other category answers (`fiber` is `camel hair`), `dimensions` of `140 × 90 cm`, `colors` of `clay #c2755a, indigo`, `location_mode` of `area`, `radius_km` of `12.0`, and `parts` with Border then Field. I deleted the post after copying this, so id 17 is not still sitting in that database.

## 2. Add a story on that post

Method and URL: `POST /api/crafts/{id}/stories`

A story is the writer's own experience with this craft. It is not the backstory, and it does not change that field.

Use `$CRAFT_ID` and `$TOKEN` from section 1. The post has to be published.

```bash
curl -sS -X POST "$BASE/api/crafts/$CRAFT_ID/stories" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"body":"I wove a smaller kilim with the same madder border last winter."}'
```

Expect `201`. The body was 8 lines, so this is the whole response.

```json
{
  "id": 1,
  "craft_id": 17,
  "body": "I wove a smaller kilim with the same madder border last winter.",
  "author_name": "Atakan İ.",
  "mine": true,
  "created_at": "2026-12-06T02:26:44.524284"
}
```

A blank body is `422`. Comments are the same shape on `POST /api/crafts/{id}/comments`. They are a separate list.

## 3. Register an account that cannot log in until the email link is opened

Method and URL: `POST /api/auth/register`

Register creates the account and a one-time link. It does not return a token. Login stays `403` until that link is opened. The link expires in 24 hours.

Use an email that is not already on the site. Do not commit the password.

```bash
curl -sS -X POST "$BASE/api/auth/register" \
  -H "Content-Type: application/json" \
  -d '{"email":"second.account.docs@example.com","password":"PASSWORD_YOU_CHOOSE","display_name":"Second Account"}'
```

Expect `201`. The body was 4 lines, so this is the whole response.

```json
{
  "email": "second.account.docs@example.com",
  "message": "Check your email for a verification link. It expires in 24 hours."
}
```

The link looks like `$BASE/verify-email?token=...`. On a machine where `SMTP_HOST` is unset, the same link is written to the server log instead of being mailed. An email that is already registered is `409`.
