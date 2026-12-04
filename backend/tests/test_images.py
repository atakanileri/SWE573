"""Craft photos (issue #25, FR-23).

A published post needs at least one photo. A draft does not. Photos are
jpeg, png, or webp, at most 7, and at most 2 MB each. The bytes are
stored in the database and served back by the image route.
"""

from tests.test_api import TINY_PNG, add_photo, auth, craft_payload, register

JPEG = b"\xff\xd8\xff" + b"\x00" * 32
WEBP = b"RIFF" + b"\x24\x00\x00\x00" + b"WEBP" + b"\x00" * 16
TEXT = b"this is not a photo"


def _draft(client, token, title="Photo draft"):
    created = client.post(
        "/api/crafts",
        json=craft_payload(title=title, status="draft"),
        headers=auth(token),
    )
    assert created.status_code == 201, created.text
    return created.json()["id"]


def test_upload_is_stored_and_served(client):
    author, _user = register(client, "photos@example.com", name="Photos")
    reader, _reader = register(client, "viewer@example.com", name="Viewer")
    craft_id = _draft(client, author)

    png = add_photo(client, author, craft_id)
    assert png.status_code == 201, png.text
    body = png.json()
    assert body["content_type"] == "image/png"
    assert body["position"] == 0
    assert body["url"] == f"/api/crafts/{craft_id}/images/{body['id']}"

    jpeg = add_photo(client, author, craft_id, payload=JPEG, name="side.jpg", content_type="image/jpeg")
    assert jpeg.status_code == 201, jpeg.text
    assert jpeg.json()["content_type"] == "image/jpeg"
    assert jpeg.json()["position"] == 1

    webp = add_photo(client, author, craft_id, payload=WEBP, name="edge.webp", content_type="image/webp")
    assert webp.status_code == 201, webp.text
    assert webp.json()["content_type"] == "image/webp"

    # Cover first. The order route makes the webp the cover.
    ordered = client.put(
        f"/api/crafts/{craft_id}/images/order",
        json={"ids": [webp.json()["id"], png.json()["id"], jpeg.json()["id"]]},
        headers=auth(author),
    )
    assert ordered.status_code == 200, ordered.text
    assert [row["id"] for row in ordered.json()] == [
        webp.json()["id"],
        png.json()["id"],
        jpeg.json()["id"],
    ]
    assert ordered.json()[0]["position"] == 0

    served = client.get(body["url"], headers=auth(reader))
    # The draft is private, so another person gets the same 404 as a missing post.
    assert served.status_code == 404

    served = client.get(body["url"], headers=auth(author))
    assert served.status_code == 200
    assert served.headers["content-type"].startswith("image/png")
    assert served.content == TINY_PNG

    published = client.put(
        f"/api/crafts/{craft_id}",
        json=craft_payload(title="Photo draft", status="published"),
        headers=auth(author),
    )
    assert published.status_code == 200, published.text
    assert [row["id"] for row in published.json()["images"]] == [
        webp.json()["id"],
        png.json()["id"],
        jpeg.json()["id"],
    ]

    public = client.get(png.json()["url"], headers=auth(reader))
    assert public.status_code == 200
    assert public.content == TINY_PNG
    assert client.get(png.json()["url"]).status_code == 401


def test_wrong_type_and_size_are_rejected(client):
    author, _user = register(client, "picky@example.com", name="Picky")
    craft_id = _draft(client, author)

    # Named like a photo, and declared as one, but the bytes are text.
    wrong = add_photo(client, author, craft_id, payload=TEXT, name="note.jpg", content_type="image/jpeg")
    assert wrong.status_code == 422
    assert "jpeg" in wrong.json()["detail"]

    too_big = b"\x89PNG\r\n\x1a\n" + b"\x00" * (2 * 1024 * 1024)
    huge = add_photo(client, author, craft_id, payload=too_big, name="big.png", content_type="image/png")
    assert huge.status_code == 422
    assert "2 MB" in huge.json()["detail"]

    listed = client.get(f"/api/crafts/{craft_id}", headers=auth(author)).json()
    assert listed["images"] == []


def test_an_eighth_photo_is_rejected(client):
    author, _user = register(client, "seven@example.com", name="Seven")
    craft_id = _draft(client, author)
    for index in range(7):
        uploaded = add_photo(client, author, craft_id, name=f"{index}.png")
        assert uploaded.status_code == 201, uploaded.text
    extra = add_photo(client, author, craft_id, name="eighth.png")
    assert extra.status_code == 422
    assert "7" in extra.json()["detail"]
    listed = client.get(f"/api/crafts/{craft_id}", headers=auth(author)).json()
    assert len(listed["images"]) == 7


def test_publish_with_no_photo_is_rejected(client):
    author, _user = register(client, "nophoto@example.com", name="No Photo")
    rejected = client.post(
        "/api/crafts",
        json=craft_payload(title="No photo yet", status="published"),
        headers=auth(author),
    )
    assert rejected.status_code == 422
    assert any("photo" in msg.lower() for msg in rejected.json()["detail"])

    draft = client.post(
        "/api/crafts",
        json=craft_payload(title="No photo yet", status="draft", description=""),
        headers=auth(author),
    )
    assert draft.status_code == 201, draft.text
    assert draft.json()["images"] == []
    assert draft.json()["status"] == "draft"

    still = client.put(
        f"/api/crafts/{draft.json()['id']}",
        json=craft_payload(title="No photo yet", status="published"),
        headers=auth(author),
    )
    assert still.status_code == 422
    assert any("photo" in msg.lower() for msg in still.json()["detail"])
    saved = client.get(f"/api/crafts/{draft.json()['id']}", headers=auth(author)).json()
    assert saved["status"] == "draft"
    assert saved["title"] == "No photo yet"


def test_photo_routes_are_in_the_schema(client):
    spec = client.get("/openapi.json").json()
    schemas = spec["components"]["schemas"]
    assert "CraftImageOut" in schemas
    assert "ImageOrderIn" in schemas
    assert "images" in schemas["CraftOut"]["properties"]
    upload = spec["paths"]["/api/crafts/{craft_id}/images"]["post"]
    assert "multipart/form-data" in upload["requestBody"]["content"]
