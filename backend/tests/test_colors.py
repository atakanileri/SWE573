"""Colors text on a craft (FR-31).

Colors stay a string on the craft. A picked color is a readable name and
a hex in that same string, for example "clay #c2755a". Older posts keep
plain words. Search matches this column. A draft is still left out of
the public search. Publishing still needs the field to be non-empty,
and it still needs a photo and a size.
"""

from tests.test_api import add_photo, auth, craft_payload, login, register


def test_a_picked_color_is_stored_and_found_by_name_or_hex(client):
    author, _user = register(client, "dyer@example.com", name="Dyer")
    colors = "clay #c2755a"
    created = client.post(
        "/api/crafts",
        json=craft_payload(title="Small bowl", status="draft", colors=colors),
        headers=auth(author),
    )
    assert created.status_code == 201, created.text
    craft_id = created.json()["id"]

    # The public search is published posts only. This one is still a draft.
    # The hex is not in the title, so this only matches the colors column.
    viewer = login(client)
    hidden = client.get("/api/crafts", params={"q": "#c2755a"}, headers=auth(viewer)).json()
    assert hidden == []

    assert add_photo(client, author, craft_id).status_code == 201
    published = client.put(
        f"/api/crafts/{craft_id}",
        json=craft_payload(title="Small bowl", status="published", colors=colors),
        headers=auth(author),
    )
    assert published.status_code == 200, published.text
    assert published.json()["colors"] == colors

    by_name = client.get("/api/crafts", params={"q": "clay #c2755a"}, headers=auth(viewer)).json()
    assert [craft["id"] for craft in by_name] == [craft_id]
    by_hex = client.get("/api/crafts", params={"q": "#c2755a"}, headers=auth(viewer)).json()
    assert [craft["id"] for craft in by_hex] == [craft_id]


def test_seeded_color_words_are_unchanged_and_searchable(client):
    token = login(client)
    feed = client.get("/api/crafts", headers=auth(token)).json()
    kilim = next(craft for craft in feed if craft["title"] == "Hand-woven Yörük kilim")
    assert kilim["colors"] == "Madder red, indigo, natural"
    found = client.get("/api/crafts", params={"q": "madder"}, headers=auth(token)).json()
    assert [craft["id"] for craft in found] == [kilim["id"]]


def test_publish_still_requires_colors_and_leaves_the_draft(client):
    author, _user = register(client, "nocolor@example.com", name="Weaver")
    created = client.post(
        "/api/crafts",
        json=craft_payload(title="Undyed cloth", status="draft", colors=""),
        headers=auth(author),
    )
    assert created.status_code == 201, created.text
    craft_id = created.json()["id"]
    assert add_photo(client, author, craft_id).status_code == 201

    rejected = client.put(
        f"/api/crafts/{craft_id}",
        json=craft_payload(title="Undyed cloth", status="published", colors=""),
        headers=auth(author),
    )
    assert rejected.status_code == 422
    assert "color" in rejected.text.lower()

    saved = client.get(f"/api/crafts/{craft_id}", headers=auth(author))
    assert saved.status_code == 200
    assert saved.json()["status"] == "draft"
    assert saved.json()["colors"] == ""
