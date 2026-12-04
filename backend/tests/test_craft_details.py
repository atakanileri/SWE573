"""Structured size, pattern, and YouTube link (issue #26).

A published post needs a unit and either height and width, or a diameter.
Depth may be empty. The numbers are stored on craft_details. The old
dimensions text is still filled in, and posts that predate the table keep
showing that text.
"""

import pytest

from app.craft_details import UNITS
from tests.test_api import auth, craft_payload, login


VIDEO = "abcdeFGHI_1"


def titles(response):
    return [craft["title"] for craft in response.json()]


def test_publish_flat_craft_without_depth(client):
    token = login(client)
    created = client.post(
        "/api/crafts",
        json=craft_payload(
            title="Flat kilim",
            height=120,
            width=180,
            depth=None,
            diameter=None,
            unit="cm",
        ),
        headers=auth(token),
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["height"] == 120
    assert body["width"] == 180
    assert body["depth"] is None
    assert body["diameter"] is None
    assert body["unit"] == "cm"
    assert body["dimensions"] == "120 × 180 cm"

    again = client.get(f"/api/crafts/{body['id']}", headers=auth(token))
    assert again.json()["depth"] is None
    assert again.json()["dimensions"] == "120 × 180 cm"


def test_publish_round_craft_with_diameter_only(client):
    token = login(client)
    created = client.post(
        "/api/crafts",
        json=craft_payload(
            title="Round basket",
            height=None,
            width=None,
            depth=None,
            diameter=25,
            unit="cm",
        ),
        headers=auth(token),
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["diameter"] == 25
    assert body["height"] is None
    assert body["width"] is None
    assert body["depth"] is None
    assert body["dimensions"] == "Ø 25 cm"


def test_height_alone_is_not_enough_to_publish(client):
    token = login(client)
    missing = client.post(
        "/api/crafts",
        json=craft_payload(title="One side only", height=10, width=None, diameter=None, unit="cm"),
        headers=auth(token),
    )
    assert missing.status_code == 422
    text = " ".join(missing.json()["detail"]).lower()
    assert "dimensions" in text
    assert "One side only" not in titles(client.get("/api/crafts", headers=auth(token)))


def test_unknown_unit_is_rejected(client):
    token = login(client)
    rejected = client.post(
        "/api/crafts",
        json=craft_payload(title="Wrong unit", unit="ft"),
        headers=auth(token),
    )
    assert rejected.status_code == 422
    assert "unit" in rejected.text.lower()
    assert "Wrong unit" not in titles(client.get("/api/crafts", headers=auth(token)))

    # The dropdown value is "inch". A capitalised word is still that unit.
    accepted = client.post(
        "/api/crafts",
        json=craft_payload(title="Inch bowl", unit="Inch"),
        headers=auth(token),
    )
    assert accepted.status_code == 201, accepted.text
    assert accepted.json()["unit"] == "inch"


def test_publish_needs_a_unit(client):
    token = login(client)
    missing = client.post(
        "/api/crafts",
        json=craft_payload(title="No unit", height=10, width=12, unit=""),
        headers=auth(token),
    )
    assert missing.status_code == 422
    assert any("unit" in msg.lower() for msg in missing.json()["detail"])


def test_zero_depth_is_rejected(client):
    token = login(client)
    rejected = client.post(
        "/api/crafts",
        json=craft_payload(title="Zero depth", depth=0),
        headers=auth(token),
    )
    assert rejected.status_code == 422


@pytest.mark.parametrize(
    "url",
    [
        f"https://www.youtube.com/watch?v={VIDEO}",
        f"https://youtu.be/{VIDEO}",
        f"https://m.youtube.com/watch?v={VIDEO}&t=30s",
        f"https://www.youtube.com/shorts/{VIDEO}",
    ],
)
def test_valid_youtube_link_is_saved(client, url):
    token = login(client)
    created = client.post(
        "/api/crafts",
        json=craft_payload(title="With a video", youtube_url=url),
        headers=auth(token),
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["youtube_url"] == url
    assert body["youtube_id"] == VIDEO

    again = client.get(f"/api/crafts/{body['id']}", headers=auth(token))
    assert again.json()["youtube_id"] == VIDEO


@pytest.mark.parametrize(
    "url",
    [
        "https://vimeo.com/123456789",
        "https://www.youtube.com/watch?v=short",
        "not a url",
        f"https://youtube.com.evil.com/watch?v={VIDEO}",
        f"https://evil.com/watch?v={VIDEO}",
        "https://www.youtube.com/playlist?list=PL123",
    ],
)
def test_invalid_youtube_link_is_rejected(client, url):
    token = login(client)
    rejected = client.post(
        "/api/crafts",
        json=craft_payload(title="Bad video", youtube_url=url, status="draft"),
        headers=auth(token),
    )
    assert rejected.status_code == 422
    assert "youtube" in rejected.text.lower()
    mine = client.get("/api/crafts?mine=true", headers=auth(token)).json()
    assert all(craft["title"] != "Bad video" for craft in mine)


def test_pattern_is_saved_and_searchable(client):
    token = login(client)
    pattern = "green kilim with yellow and blue crosses"
    created = client.post(
        "/api/crafts",
        json=craft_payload(
            title="Patterned kilim",
            height=410,
            width=820,
            depth=None,
            unit="cm",
            pattern=f"  {pattern}  ",
        ),
        headers=auth(token),
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["pattern"] == pattern
    assert body["dimensions"] == "410 × 820 cm"

    again = client.get(f"/api/crafts/{body['id']}", headers=auth(token))
    assert again.json()["pattern"] == pattern

    by_pattern = client.get("/api/crafts?q=blue%20crosses", headers=auth(token)).json()
    assert body["id"] in [craft["id"] for craft in by_pattern]

    by_size = client.get("/api/crafts?q=410", headers=auth(token)).json()
    assert body["id"] in [craft["id"] for craft in by_size]


def test_old_posts_still_show_the_text_dimensions(client):
    token = login(client)
    feed = client.get("/api/crafts", headers=auth(token)).json()
    kilim = next(craft for craft in feed if craft["title"] == "Hand-woven Yörük kilim")
    assert "120" in kilim["dimensions"]
    assert kilim["height"] is None
    assert kilim["width"] is None
    assert kilim["depth"] is None
    assert kilim["diameter"] is None
    assert kilim["unit"] == ""
    assert kilim["pattern"] == ""
    assert kilim["youtube_url"] == ""
    assert kilim["youtube_id"] == ""


def test_a_draft_save_does_not_erase_an_old_size_text(client):
    token = login(client)
    feed = client.get("/api/crafts", headers=auth(token)).json()
    kilim = next(craft for craft in feed if craft["title"] == "Hand-woven Yörük kilim")
    assert kilim["owner"] is True
    saved = client.put(
        f"/api/crafts/{kilim['id']}",
        json={"title": kilim["title"], "status": "draft"},
        headers=auth(token),
    )
    assert saved.status_code == 200, saved.text
    body = saved.json()
    assert body["status"] == "draft"
    assert body["dimensions"] == kilim["dimensions"]
    assert body["height"] is None
    assert body["unit"] == ""


def test_openapi_lists_the_new_fields(client):
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    incoming = schemas["CraftIn"]["properties"]
    outgoing = schemas["CraftOut"]["properties"]
    for name in ("height", "width", "depth", "diameter", "unit", "pattern", "youtube_url"):
        assert name in incoming, name
        assert name in outgoing, name
    assert "youtube_id" in outgoing
    assert "dimensions" not in incoming
    assert "dimensions" in outgoing
    unit_schema = str(incoming["unit"])
    for unit in UNITS:
        assert unit in unit_schema
    description = schemas["CraftIn"].get("description", "")
    assert "diameter" in description
    assert "Depth" in description or "depth" in description
