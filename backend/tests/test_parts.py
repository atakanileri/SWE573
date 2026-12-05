"""Multipart crafts (issue #27, FR-28).

A poster can list the pieces of one craft. Each piece has a name, a
material, a color, and a short detail. The rows live in craft_parts.
A craft with no parts still publishes. Publishing still needs a photo
and a size (height and width, or a diameter, with a unit).
"""

from tests.test_api import auth, craft_payload, create_published, login, register

RIM = {
    "name": "Rim",
    "material": "clay",
    "color": "terracotta",
    "details": "The lip of the bowl.",
}
FOOT = {
    "name": "Foot",
    "material": "clay",
    "color": "brown",
    "details": "The base it stands on.",
}


def test_a_published_craft_keeps_its_parts_in_order(client):
    author, _user = register(client, "parts@example.com", name="Potter")
    published = create_published(client, author, title="Two-part bowl", parts=[RIM, FOOT])
    body = published.json()
    assert body["status"] == "published"
    assert body["parts"] == [RIM, FOOT]

    viewer, _other = register(client, "viewer-parts@example.com", name="Viewer")
    fetched = client.get(f"/api/crafts/{body['id']}", headers=auth(viewer))
    assert fetched.status_code == 200
    assert fetched.json()["parts"] == [RIM, FOOT]


def test_a_craft_with_no_parts_still_publishes(client):
    author, _user = register(client, "onepiece@example.com", name="Weaver")
    published = create_published(client, author, title="Plain kilim")
    assert published.json()["status"] == "published"
    assert published.json()["parts"] == []


def test_saving_again_replaces_the_part_list(client):
    author, _user = register(client, "replace-parts@example.com", name="Potter")
    published = create_published(client, author, title="Bowl", parts=[RIM, FOOT])
    craft_id = published.json()["id"]

    updated = client.put(
        f"/api/crafts/{craft_id}",
        json=craft_payload(title="Bowl", status="published", parts=[FOOT]),
        headers=auth(author),
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["parts"] == [FOOT]

    cleared = client.put(
        f"/api/crafts/{craft_id}",
        json=craft_payload(title="Bowl", status="published", parts=[]),
        headers=auth(author),
    )
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["status"] == "published"
    assert cleared.json()["parts"] == []


def test_a_bad_part_does_not_wipe_the_saved_list(client):
    author, _user = register(client, "keep-parts@example.com", name="Potter")
    published = create_published(client, author, title="Keep the rim", parts=[RIM])
    craft_id = published.json()["id"]

    blank = client.put(
        f"/api/crafts/{craft_id}",
        json=craft_payload(
            title="Keep the rim",
            status="published",
            parts=[{"name": "   ", "material": "wool", "color": "red", "details": "x"}],
        ),
        headers=auth(author),
    )
    assert blank.status_code == 422

    # The publish check runs before the write. A missing description must
    # leave the saved parts alone, even when the new list is empty.
    rejected = client.put(
        f"/api/crafts/{craft_id}",
        json=craft_payload(title="Keep the rim", description="", status="published", parts=[]),
        headers=auth(author),
    )
    assert rejected.status_code == 422

    again = client.get(f"/api/crafts/{craft_id}", headers=auth(author))
    assert again.json()["parts"] == [RIM]
    assert again.json()["status"] == "published"


def test_a_draft_can_store_parts_before_it_has_a_photo(client):
    author, _user = register(client, "draft-parts@example.com", name="Potter")
    created = client.post(
        "/api/crafts",
        json=craft_payload(
            status="draft",
            title="Unfinished bowl",
            description="",
            parts=[{"name": "  Warp  "}],
        ),
        headers=auth(author),
    )
    assert created.status_code == 201, created.text
    assert created.json()["status"] == "draft"
    assert created.json()["parts"] == [
        {"name": "Warp", "material": "", "color": "", "details": ""},
    ]

    other, _user = register(client, "not-the-author@example.com", name="Other")
    hidden = client.get(f"/api/crafts/{created.json()['id']}", headers=auth(other))
    assert hidden.status_code == 404


def test_more_than_twelve_parts_is_rejected(client):
    author, _user = register(client, "many-parts@example.com", name="Potter")
    many = [
        {"name": f"Part {index}", "material": "wool", "color": "red", "details": "a bit"}
        for index in range(13)
    ]
    created = client.post(
        "/api/crafts",
        json=craft_payload(status="draft", title="Too many", parts=many),
        headers=auth(author),
    )
    assert created.status_code == 422


def test_someone_else_cannot_change_the_parts(client):
    author, _user = register(client, "owner-parts@example.com", name="Owner")
    published = create_published(client, author, title="Owned bowl", parts=[RIM])
    craft_id = published.json()["id"]
    other, _user = register(client, "thief-parts@example.com", name="Other")
    denied = client.put(
        f"/api/crafts/{craft_id}",
        json=craft_payload(title="Owned bowl", status="published", parts=[FOOT]),
        headers=auth(other),
    )
    assert denied.status_code == 403
    again = client.get(f"/api/crafts/{craft_id}", headers=auth(author))
    assert again.json()["parts"] == [RIM]


def test_deleting_the_craft_deletes_its_parts(client):
    author, _user = register(client, "delete-parts@example.com", name="Owner")
    published = create_published(client, author, title="Gone bowl", parts=[RIM, FOOT])
    craft_id = published.json()["id"]
    deleted = client.delete(f"/api/crafts/{craft_id}", headers=auth(author))
    assert deleted.status_code == 204
    missing = client.get(f"/api/crafts/{craft_id}", headers=auth(author))
    assert missing.status_code == 404

    # The admin path deletes the same rows. A leftover part would make
    # the database refuse the craft delete.
    again = create_published(client, author, title="Admin deletes this", parts=[FOOT])
    admin = login(client)
    removed = client.delete(f"/api/admin/crafts/{again.json()['id']}", headers=auth(admin))
    assert removed.status_code == 204


def test_the_part_shape_is_in_the_api_docs(client):
    spec = client.get("/openapi.json")
    assert spec.status_code == 200
    schemas = spec.json()["components"]["schemas"]
    assert set(schemas["CraftPartIn"]["properties"]) == {"name", "material", "color", "details"}
    assert "parts" in schemas["CraftIn"]["properties"]
    assert "parts" in schemas["CraftOut"]["properties"]
