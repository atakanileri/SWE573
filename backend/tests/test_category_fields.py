"""Category-specific fields (issue #29, FR-29).

Picking Textiles, Pottery, and the other listed categories can store a
few extra answers. They are optional: a publish with none still works.
The answers are a new table, not new columns on crafts.
"""

from sqlalchemy import inspect

from app.category_fields import CATALOG
from tests.test_api import auth, craft_payload, create_published, login, register


def _values(body):
    return {row["key"]: row["value"] for row in body["category_fields"]}


def test_the_catalog_lists_each_category_and_other(client):
    assert client.get("/api/category-fields").status_code == 401
    token, _user = register(client, "fields@example.com", name="Fields")
    listed = client.get("/api/category-fields", headers=auth(token))
    assert listed.status_code == 200, listed.text
    catalog = listed.json()
    assert set(catalog) == set(CATALOG)
    for name, fields in catalog.items():
        assert [field["key"] for field in fields] == [field["key"] for field in CATALOG[name]]
        for field in fields:
            assert field["options"][-1] == "Other"
            assert len(field["options"]) >= 2
    assert "Wool" in catalog["Textiles"][1]["options"]
    assert "Necklace" in catalog["Jewelry"][0]["options"]

    spec = client.get("/openapi.json").json()
    assert "/api/category-fields" in spec["paths"]
    assert "category_fields" in spec["components"]["schemas"]["CraftOut"]["properties"]


def test_answers_are_a_new_table(client):
    # client starts the app, which runs create_all.
    import app.database as database

    tables = set(inspect(database.engine).get_table_names())
    assert "craft_category_fields" in tables
    columns = {col["name"] for col in inspect(database.engine).get_columns("craft_category_fields")}
    assert columns == {"id", "craft_id", "field_key", "value"}
    craft_columns = {col["name"] for col in inspect(database.engine).get_columns("crafts")}
    assert "technique" not in craft_columns
    assert "fiber" not in craft_columns


def test_publishing_does_not_need_category_fields(client):
    author, _user = register(client, "plain@example.com", name="Plain")
    published = create_published(client, author)
    assert published.json()["category_fields"] == []


def test_textile_answers_are_saved_and_shown(client):
    author, _user = register(client, "weaver@example.com", name="Weaver")
    reader, _reader = register(client, "guest@example.com", name="Guest")
    published = create_published(
        client,
        author,
        category_fields={
            "technique": "Kilim weaving",
            "fiber": "Wool",
            "motif_name": "Eli belinde",
        },
    )
    body = published.json()
    assert body["category_fields"] == [
        {"key": "technique", "label": "Technique", "value": "Kilim weaving"},
        {"key": "fiber", "label": "Fiber", "value": "Wool"},
        {"key": "motif_name", "label": "Motif name", "value": "Eli belinde"},
    ]
    seen = client.get(f"/api/crafts/{body['id']}", headers=auth(reader))
    assert seen.status_code == 200
    assert seen.json()["category_fields"] == body["category_fields"]


def test_other_is_the_typed_text(client):
    author, _user = register(client, "other@example.com", name="Other")
    published = create_published(
        client,
        author,
        category_fields={"fiber": "  camel hair  ", "technique": "Other"},
    )
    # A bare Other is the empty text box, so it is not stored.
    assert _values(published.json()) == {"fiber": "camel hair"}


def test_a_long_answer_and_an_unknown_field_are_rejected(client):
    author, _user = register(client, "badfield@example.com", name="Bad")
    too_long = client.post(
        "/api/crafts",
        json=craft_payload(status="draft", category_fields={"fiber": "x" * 81}),
        headers=auth(author),
    )
    assert too_long.status_code == 422
    assert any("80" in msg for msg in too_long.json()["detail"])

    unknown = client.post(
        "/api/crafts",
        json=craft_payload(status="draft", category_fields={"sparkle": "yes"}),
        headers=auth(author),
    )
    assert unknown.status_code == 422
    assert any("sparkle" in msg for msg in unknown.json()["detail"])

    wrong_category = client.post(
        "/api/crafts",
        json=craft_payload(status="draft", category="Pottery", category_fields={"fiber": "Wool"}),
        headers=auth(author),
    )
    assert wrong_category.status_code == 422
    assert any("fiber" in msg for msg in wrong_category.json()["detail"])


def test_changing_category_replaces_the_answers(client):
    author, _user = register(client, "switch@example.com", name="Switch")
    published = create_published(client, author, category_fields={"fiber": "Wool"})
    craft_id = published.json()["id"]
    updated = client.put(
        f"/api/crafts/{craft_id}",
        json=craft_payload(category="Pottery", category_fields={"form": "Bowl", "clay_type": "Terracotta"}),
        headers=auth(author),
    )
    assert updated.status_code == 200, updated.text
    assert _values(updated.json()) == {"form": "Bowl", "clay_type": "Terracotta"}


def test_a_rejected_publish_leaves_the_answers(client):
    author, _user = register(client, "keep@example.com", name="Keep")
    published = create_published(client, author, category_fields={"fiber": "Wool"})
    craft_id = published.json()["id"]
    rejected = client.put(
        f"/api/crafts/{craft_id}",
        json=craft_payload(location_text="", category_fields={"fiber": "Silk"}),
        headers=auth(author),
    )
    assert rejected.status_code == 422
    kept = client.get(f"/api/crafts/{craft_id}", headers=auth(author))
    assert _values(kept.json()) == {"fiber": "Wool"}


def test_a_category_with_no_list_rejects_extra_fields(client):
    admin = login(client)
    added = client.post(
        "/api/proposals",
        json={"kind": "category", "name": "Baskets"},
        headers=auth(admin),
    )
    assert added.status_code == 201, added.text
    assert added.json()["status"] == "official"
    author, _user = register(client, "basket@example.com", name="Basket")
    blocked = client.post(
        "/api/crafts",
        json=craft_payload(status="draft", category="Baskets", category_fields={"fiber": "Wool"}),
        headers=auth(author),
    )
    assert blocked.status_code == 422
    made = create_published(client, author, category="Baskets", tags=["wool"])
    assert made.json()["category_fields"] == []


def test_metalwork_fields_once_the_category_is_official(client):
    admin = login(client)
    added = client.post(
        "/api/proposals",
        json={"kind": "category", "name": "Metalwork"},
        headers=auth(admin),
    )
    assert added.status_code == 201, added.text
    assert added.json()["name"] == "Metalwork"
    author, _user = register(client, "smith@example.com", name="Smith")
    published = create_published(
        client,
        author,
        category="Metalwork",
        tags=["silver"],
        category_fields={"metal": "Copper", "technique": "Hammering", "object_type": "Tray"},
    )
    assert _values(published.json()) == {
        "metal": "Copper",
        "technique": "Hammering",
        "object_type": "Tray",
    }


def test_deleting_the_post_removes_the_answers(client):
    author, _user = register(client, "gone@example.com", name="Gone")
    published = create_published(client, author, category_fields={"fiber": "Silk"})
    craft_id = published.json()["id"]
    deleted = client.delete(f"/api/crafts/{craft_id}", headers=auth(author))
    assert deleted.status_code == 204
    assert client.get(f"/api/crafts/{craft_id}", headers=auth(author)).status_code == 404
