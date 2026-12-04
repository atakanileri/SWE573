"""Map location: a pin, or an area with a radius (issue #18).

The place name is still required to publish. Coordinates are optional.
An area hides the exact point from everyone except the author.
Older posts that already have coordinates and no craft_locations row
are still returned as a pin.

Publishing also needs one photo and a size: height and width, or a
diameter, plus a unit. These tests send height 12, width 18, and cm.
"""

from sqlalchemy import inspect

from tests.test_api import auth, craft_payload, create_published, login, register

# A published craft needs a size as well as a photo. The photo is added
# inside create_published. The size is these three fields.
SIZE = {"height": 12, "width": 18, "unit": "cm"}


def publish(client, token, **overrides):
    fields = dict(SIZE)
    fields.update(overrides)
    return create_published(client, token, **fields)

import app.database as database


def test_radius_lives_in_a_new_table(client):
    # create_all can add this table. It cannot add a column to crafts.
    names = set(inspect(database.engine).get_table_names())
    assert "craft_locations" in names
    craft_columns = {col["name"] for col in inspect(database.engine).get_columns("crafts")}
    assert "latitude" in craft_columns
    assert "longitude" in craft_columns
    assert "radius_km" not in craft_columns
    assert "location_mode" not in craft_columns
    detail_columns = {col["name"] for col in inspect(database.engine).get_columns("craft_locations")}
    assert detail_columns == {"craft_id", "mode", "radius_km"}


def test_openapi_describes_pin_and_area(client):
    spec = client.get("/openapi.json").json()
    schemas = spec["components"]["schemas"]
    incoming = schemas["CraftIn"]["properties"]
    outgoing = schemas["CraftOut"]["properties"]
    for name in ("location_mode", "radius_km", "latitude", "longitude"):
        assert name in incoming, name
        assert name in outgoing, name
    assert "circle_latitude" in outgoing
    assert "circle_longitude" in outgoing
    # Optional numbers are anyOf [number, null]. The bounds sit on the number.
    radius = incoming["radius_km"]["anyOf"][0]
    assert radius["minimum"] == 1
    assert radius["maximum"] == 50
    modes = incoming["location_mode"]["anyOf"][0]["enum"]
    assert modes == ["pin", "area"]
    assert "circle" in outgoing["circle_latitude"]["description"]


def test_a_pin_stores_the_point_and_no_radius(client):
    token = login(client)
    # A publish needs a photo, so this saves a draft, uploads one, then publishes.
    created = publish(client, token, location_mode="pin", radius_km=None)
    body = created.json()
    assert body["location_mode"] == "pin"
    assert body["latitude"] == 36.8
    assert body["longitude"] == 34.0
    assert body["radius_km"] is None
    assert body["circle_latitude"] is None
    assert body["circle_longitude"] is None


def test_a_pin_needs_coordinates_and_rejects_a_radius(client):
    token = login(client)
    missing = client.post(
        "/api/crafts",
        json=craft_payload(location_mode="pin", latitude=None, longitude=None, radius_km=None),
        headers=auth(token),
    )
    assert missing.status_code == 422
    assert any("pin" in msg.lower() for msg in missing.json()["detail"])

    with_radius = client.post(
        "/api/crafts",
        json=craft_payload(location_mode="pin", radius_km=10),
        headers=auth(token),
    )
    assert with_radius.status_code == 422
    assert any("radius" in msg.lower() for msg in with_radius.json()["detail"])


def test_an_area_needs_a_center_and_a_radius_from_1_to_50(client):
    token = login(client)
    no_center = client.post(
        "/api/crafts",
        json=craft_payload(
            location_mode="area",
            latitude=None,
            longitude=None,
            radius_km=10,
        ),
        headers=auth(token),
    )
    assert no_center.status_code == 422
    assert any("center" in msg.lower() for msg in no_center.json()["detail"])

    no_radius = client.post(
        "/api/crafts",
        json=craft_payload(location_mode="area", radius_km=None),
        headers=auth(token),
    )
    assert no_radius.status_code == 422
    assert any("radius" in msg.lower() for msg in no_radius.json()["detail"])

    stray_radius = client.post(
        "/api/crafts",
        json=craft_payload(radius_km=10),
        headers=auth(token),
    )
    assert stray_radius.status_code == 422
    assert any("area" in msg.lower() for msg in stray_radius.json()["detail"])

    for bad in (0, 0.5, 51, 80):
        response = client.post(
            "/api/crafts",
            json=craft_payload(location_mode="area", radius_km=bad),
            headers=auth(token),
        )
        assert response.status_code == 422, bad
        assert "radius" in response.text.lower()

    for good in (1, 10, 50):
        response = publish(
            client, token, title=f"Area {good}", location_mode="area", radius_km=good
        )
        assert response.json()["radius_km"] == good
        assert response.json()["location_mode"] == "area"


def test_publish_still_requires_a_place_name(client):
    token = login(client)
    # A pin is not a substitute for the place name.
    missing = client.post(
        "/api/crafts",
        json=craft_payload(location_text="", location_mode="pin"),
        headers=auth(token),
    )
    assert missing.status_code == 422
    assert any("location" in msg.lower() for msg in missing.json()["detail"])

    # The place name alone is still enough. The map point is optional.
    # The photo is not: publish goes through a draft and one upload.
    named = publish(
        client,
        token,
        title="Named only",
        location_text="Toros, Mersin",
        latitude=None,
        longitude=None,
    )
    body = named.json()
    assert body["location_text"] == "Toros, Mersin"
    assert body["location_mode"] is None
    assert body["latitude"] is None
    assert body["longitude"] is None


def test_other_people_see_a_pin_but_not_the_exact_point_of_an_area(client):
    author, _user = register(client, "mapper@example.com", name="Mapper")
    other, _other = register(client, "reader@example.com", name="Reader")

    pin = publish(client, author, title="Exact kilim", location_mode="pin")
    pin_id = pin.json()["id"]
    seen_pin = client.get(f"/api/crafts/{pin_id}", headers=auth(other)).json()
    assert seen_pin["location_mode"] == "pin"
    assert seen_pin["latitude"] == 36.8
    assert seen_pin["longitude"] == 34.0
    assert seen_pin["owner"] is False

    area = publish(
        client, author, title="Somewhere in the Toros", location_mode="area", radius_km=12
    )
    area_id = area.json()["id"]
    # The author still has the center, so the form can open it again.
    mine = client.get(f"/api/crafts/{area_id}", headers=auth(author)).json()
    assert mine["owner"] is True
    assert mine["latitude"] == 36.8
    assert mine["longitude"] == 34.0
    assert mine["radius_km"] == 12
    assert mine["circle_latitude"] == 36.8
    assert mine["circle_longitude"] == 34.0

    # Someone else gets the circle, not the exact point fields.
    theirs = client.get(f"/api/crafts/{area_id}", headers=auth(other)).json()
    assert theirs["location_mode"] == "area"
    assert theirs["radius_km"] == 12
    assert theirs["latitude"] is None
    assert theirs["longitude"] is None
    assert theirs["circle_latitude"] == 36.8
    assert theirs["circle_longitude"] == 34.0

    feed = client.get("/api/crafts", headers=auth(other)).json()
    listed = next(craft for craft in feed if craft["id"] == area_id)
    assert listed["latitude"] is None
    assert listed["longitude"] is None
    assert listed["circle_latitude"] == 36.8


def test_older_posts_with_coordinates_stay_pins(client):
    # The sample kilim was inserted with latitude and longitude and no
    # craft_locations row. Both the author and someone else still see the point.
    owner = login(client)
    other, _user = register(client, "visitor@example.com", name="Visitor")
    feed = client.get("/api/crafts", headers=auth(owner)).json()
    kilim = next(craft for craft in feed if craft["title"] == "Hand-woven Yörük kilim")
    assert kilim["owner"] is True
    assert kilim["location_mode"] == "pin"
    assert kilim["latitude"] == 36.8
    assert kilim["longitude"] == 34.0
    assert kilim["radius_km"] is None

    seen = client.get(f"/api/crafts/{kilim['id']}", headers=auth(other)).json()
    assert seen["location_mode"] == "pin"
    assert seen["latitude"] == 36.8
    assert seen["longitude"] == 34.0


def test_switching_an_area_to_a_pin_shows_the_point_again(client):
    author, _user = register(client, "switcher@example.com", name="Switcher")
    other, _other = register(client, "watcher@example.com", name="Watcher")
    created = publish(
        client, author, title="Movable", location_mode="area", radius_km=8
    )
    craft_id = created.json()["id"]
    updated = client.put(
        f"/api/crafts/{craft_id}",
        json=craft_payload(title="Movable", location_mode="pin", radius_km=None),
        headers=auth(author),
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["location_mode"] == "pin"
    assert updated.json()["radius_km"] is None
    seen = client.get(f"/api/crafts/{craft_id}", headers=auth(other)).json()
    assert seen["latitude"] == 36.8
    assert seen["longitude"] == 34.0
    assert seen["circle_latitude"] is None


def test_deleting_a_craft_also_deletes_its_location_row(client):
    author, _user = register(client, "remover@example.com", name="Remover")
    created = publish(
        client, author, title="Gone soon", location_mode="area", radius_km=5
    )
    craft_id = created.json()["id"]
    deleted = client.delete(f"/api/crafts/{craft_id}", headers=auth(author))
    assert deleted.status_code == 204, deleted.text
    assert client.get(f"/api/crafts/{craft_id}", headers=auth(author)).status_code == 404

    # The admin path deletes any post, including one that has a location row.
    admin = login(client)
    again = publish(client, author, title="Admin deletes this", location_mode="pin")
    craft_id = again.json()["id"]
    removed = client.delete(f"/api/admin/crafts/{craft_id}", headers=auth(admin))
    assert removed.status_code == 204, removed.text
    assert client.get(f"/api/crafts/{craft_id}", headers=auth(admin)).status_code == 404
