"""API tests for the prototype.

They use FastAPI's TestClient, which calls the app in-process. No server
has to be running. Each test gets a fresh SQLite file (see conftest.py)
that is seeded with the sample crafts.
"""

import logging

DEMO_EMAIL = "atakan@example.com"
DEMO_PASSWORD = "password"


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def login(client, email=DEMO_EMAIL, password=DEMO_PASSWORD):
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["token"]


def _verification_token(call):
    """Run call() and pull the one-time token out of the log line.

    SMTP is off in tests, so mail.py logs the link instead of sending it.
    """
    messages = []

    class Grab(logging.Handler):
        def emit(self, record):
            messages.append(record.getMessage())

    handler = Grab()
    logger = logging.getLogger("crafts")
    old_level = logger.level
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    try:
        result = call()
    finally:
        logger.removeHandler(handler)
        logger.setLevel(old_level)
    token = ""
    marker = "/verify-email?token="
    for message in messages:
        if marker in message:
            token = message.split(marker, 1)[1].strip().split()[0]
    assert token, messages
    return result, token


def register_unverified(client, email, name="Test User", password="secret123"):
    """Create an account and return the response plus the raw email token."""

    def call():
        return client.post(
            "/api/auth/register",
            json={"email": email, "password": password, "display_name": name},
        )

    response, token = _verification_token(call)
    assert response.status_code == 201, response.text
    return response, token


def register(client, email, name="Test User", password="secret123"):
    """Register, open the verification link, then log in.

    Other tests need a normal logged-in user. The email check itself
    is in test_email.py.
    """
    _response, raw = register_unverified(client, email, name, password)
    verified = client.get("/verify-email", params={"token": raw})
    assert verified.status_code == 200, verified.text
    logged_in = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert logged_in.status_code == 200, logged_in.text
    body = logged_in.json()
    return body["token"], body["user"]


# A real 1x1 PNG. The upload route checks the file signature, and the
# bytes that come back from the image route should be these same bytes.
TINY_PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de"
    "0000000c49444154789c63f8cfc0000003010100c9fe92ef0000000049454e44ae426082"
)


def add_photo(client, token, craft_id, payload=None, name="cover.png", content_type="image/png"):
    response = client.post(
        f"/api/crafts/{craft_id}/images",
        files={"file": (name, TINY_PNG if payload is None else payload, content_type)},
        headers=auth(token),
    )
    return response


def create_published(client, token, **overrides):
    """Save a draft, attach one photo, then publish.

    POST with status=published and no photo is rejected. This is the
    order the page uses.
    """
    created = client.post(
        "/api/crafts",
        json=craft_payload(status="draft", **overrides),
        headers=auth(token),
    )
    assert created.status_code == 201, created.text
    craft_id = created.json()["id"]
    uploaded = add_photo(client, token, craft_id)
    assert uploaded.status_code == 201, uploaded.text
    published = client.put(
        f"/api/crafts/{craft_id}",
        json=craft_payload(status="published", **overrides),
        headers=auth(token),
    )
    assert published.status_code == 200, published.text
    return published


def craft_payload(**overrides):
    data = {
        "title": "Test kilim",
        "description": "A small test post.",
        "image_url": "",
        "category": "Textiles",
        "tags": ["wool"],
        "height": 10,
        "width": 10,
        "depth": None,
        "diameter": None,
        "unit": "cm",
        "pattern": "",
        "youtube_url": "",
        "colors": "red",
        "tools": "loom",
        "backstory": "Made while checking the prototype.",
        "note": "A note.",
        "location_text": "Toros, Mersin",
        "latitude": 36.8,
        "longitude": 34.0,
        "status": "published",
    }
    data.update(overrides)
    return data


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_docs_list_the_routes(client):
    docs = client.get("/docs")
    assert docs.status_code == 200
    assert "swagger" in docs.text.lower()

    spec = client.get("/openapi.json")
    assert spec.status_code == 200
    paths = spec.json()["paths"]
    expected = [
        "/health",
        "/api/counter",
        "/api/auth/register",
        "/api/auth/login",
        "/api/auth/resend-verification",
        "/api/auth/logout",
        "/api/auth/me",
        "/verify-email",
        "/api/categories",
        "/api/tags",
        "/api/crafts",
        "/api/crafts/{craft_id}",
        "/api/crafts/{craft_id}/images",
        "/api/crafts/{craft_id}/images/{image_id}",
        "/api/crafts/{craft_id}/images/order",
        "/api/crafts/{craft_id}/favorite",
        "/api/crafts/{craft_id}/reports",
        "/api/crafts/{craft_id}/stories",
        "/api/crafts/{craft_id}/stories/{story_id}",
        "/api/crafts/{craft_id}/comments",
        "/api/crafts/{craft_id}/comments/{comment_id}",
        "/api/reports",
        "/api/admin/reports",
        "/api/admin/reports/{report_id}/dismiss",
        "/api/admin/reports/{report_id}/hide",
        "/api/admin/hidden",
        "/api/admin/crafts/{craft_id}/restore",
        "/api/admin/crafts/{craft_id}",
        "/api/proposals",
        "/api/proposals/{proposal_id}/approve",
        "/api/proposals/{proposal_id}/reject",
        "/api/visits",
        "/api/admin/analytics",
    ]
    for path in expected:
        assert path in paths, path
    assert "get" in paths["/api/counter"]
    assert "post" in paths["/api/counter"]
    assert "post" in paths["/api/visits"]
    assert "get" in paths["/api/admin/analytics"]
    schemas = spec.json()["components"]["schemas"]
    assert "StoryIn" in schemas
    assert "CommentIn" in schemas
    assert "ContributionOut" in schemas
    assert schemas["StoryIn"]["properties"]["body"]["maxLength"] == 2000
    assert schemas["CommentIn"]["properties"]["body"]["maxLength"] == 1000
    assert set(schemas["RegisterOut"]["properties"]) == {"email", "message"}
    assert set(schemas["AnalyticsOut"]["properties"]) == {
        "visits",
        "new_users",
        "new_posts",
        "days",
    }
    window = schemas["CountWindow"]["properties"]
    assert set(window) == {"total", "last_7_days", "last_30_days"}
    assert set(schemas["DayCount"]["properties"]) == {
        "date",
        "visits",
        "new_users",
        "new_posts",
    }


def test_homepage_is_served(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Indigenous Crafts" in response.text
    assert "Resend verification email" in response.text
    assert "Create an account" in response.text
    # The login card used to show the demo password and a prototype note.
    assert "atakan@example.com" not in response.text
    assert "Demo account" not in response.text
    assert "Forgot password" not in response.text
    script = client.get("/app.js")
    assert script.status_code == 200
    assert "verification is skipped" not in script.text


def test_counter_starts_at_zero_and_increments(client):
    first = client.get("/api/counter")
    assert first.status_code == 200
    assert first.json() == {"count": 0}

    bumped = client.post("/api/counter")
    assert bumped.status_code == 200
    assert bumped.json() == {"count": 1}

    again = client.post("/api/counter")
    assert again.json()["count"] == 2

    # GET reads the same row, it does not reset it.
    assert client.get("/api/counter").json()["count"] == 2


def test_crafts_require_login(client):
    assert client.get("/api/crafts").status_code == 401
    assert client.get("/api/crafts/1").status_code == 401
    assert client.post("/api/crafts", json=craft_payload()).status_code == 401


def test_login_and_seeded_feed(client):
    token = login(client)
    me = client.get("/api/auth/me", headers=auth(token))
    assert me.status_code == 200
    assert me.json()["email"] == DEMO_EMAIL
    assert me.json()["display_name"] == "Atakan İ."

    feed = client.get("/api/crafts", headers=auth(token))
    assert feed.status_code == 200
    crafts = feed.json()
    assert len(crafts) >= 16
    titles = [craft["title"] for craft in crafts]
    assert titles[0] == "Hand-woven Yörük kilim"
    # The feed is for logged-in people, but other people's emails stay hidden.
    assert "email" not in crafts[0]
    assert crafts[0]["author_name"] == "Atakan İ."
    assert crafts[0]["owner"] is True
    assert "location_text" in crafts[0]


def test_wrong_password(client):
    response = client.post(
        "/api/auth/login",
        json={"email": DEMO_EMAIL, "password": "not-the-password"},
    )
    assert response.status_code == 401


def test_register_and_reject_duplicate(client):
    response = client.post(
        "/api/auth/register",
        json={"email": "new@example.com", "password": "secret123", "display_name": "New Person"},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["email"] == "new@example.com"
    assert "verification" in body["message"].lower()
    assert "token" not in body
    assert "password_hash" not in response.text

    blocked = client.post(
        "/api/auth/login",
        json={"email": "new@example.com", "password": "secret123"},
    )
    assert blocked.status_code == 403
    assert "verify" in blocked.json()["detail"].lower()

    duplicate = client.post(
        "/api/auth/register",
        json={"email": "New@Example.com", "password": "secret123", "display_name": "Again"},
    )
    assert duplicate.status_code == 409


def test_create_craft_appears_in_the_feed(client):
    token = login(client)
    created = create_published(client, token, title="Brand new basket")
    body = created.json()
    assert body["title"] == "Brand new basket"
    assert body["owner"] is True
    assert body["status"] == "published"
    assert body["author_name"] == "Atakan İ."

    feed = client.get("/api/crafts", headers=auth(token)).json()
    assert feed[0]["id"] == body["id"]

    one = client.get(f"/api/crafts/{body['id']}", headers=auth(token))
    assert one.status_code == 200
    assert one.json()["location_text"] == "Toros, Mersin"


def test_publish_requires_location_and_real_tags(client):
    token = login(client)
    missing = client.post(
        "/api/crafts",
        json=craft_payload(location_text="", latitude=None, longitude=None),
        headers=auth(token),
    )
    assert missing.status_code == 422
    assert any("location" in msg.lower() for msg in missing.json()["detail"])

    bad_tag = client.post(
        "/api/crafts",
        json=craft_payload(tags=["not-a-real-tag"]),
        headers=auth(token),
    )
    assert bad_tag.status_code == 422

    bad_url = client.post(
        "/api/crafts",
        json=craft_payload(image_url="javascript:alert(1)"),
        headers=auth(token),
    )
    assert bad_url.status_code == 422


def test_draft_is_private_until_the_author_publishes_it(client):
    author, _user = register(client, "author@example.com", name="Author")
    other, _other = register(client, "other@example.com", name="Other")

    created = client.post(
        "/api/crafts",
        json=craft_payload(title="Secret draft", status="draft", location_text=""),
        headers=auth(author),
    )
    assert created.status_code == 201, created.text
    draft_id = created.json()["id"]
    assert created.json()["status"] == "draft"

    # The other person cannot see it in the feed or by id.
    public_feed = client.get("/api/crafts", headers=auth(other)).json()
    assert all(craft["id"] != draft_id for craft in public_feed)
    assert client.get(f"/api/crafts/{draft_id}", headers=auth(other)).status_code == 404

    mine = client.get("/api/crafts?mine=true&status=draft", headers=auth(author)).json()
    assert [craft["id"] for craft in mine] == [draft_id]

    # Publishing is an update of the same row, not a second post.
    # The photo has to be there first. A publish with none is rejected.
    assert add_photo(client, author, draft_id).status_code == 201
    published = client.put(
        f"/api/crafts/{draft_id}",
        json=craft_payload(title="Secret draft", status="published"),
        headers=auth(author),
    )
    assert published.status_code == 200, published.text
    assert published.json()["status"] == "published"
    public_feed = client.get("/api/crafts", headers=auth(other)).json()
    assert any(craft["id"] == draft_id for craft in public_feed)


def test_only_the_author_can_edit_or_delete(client):
    author, _user = register(client, "owner@example.com", name="Owner")
    other, _other = register(client, "stranger@example.com", name="Stranger")
    created = create_published(client, author).json()
    craft_id = created["id"]

    forbidden = client.put(
        f"/api/crafts/{craft_id}",
        json=craft_payload(title="Hijacked"),
        headers=auth(other),
    )
    assert forbidden.status_code == 403

    deleted = client.delete(f"/api/crafts/{craft_id}", headers=auth(other))
    assert deleted.status_code == 403

    assert client.delete(f"/api/crafts/{craft_id}", headers=auth(author)).status_code == 204
    assert client.get(f"/api/crafts/{craft_id}", headers=auth(author)).status_code == 404


def test_search_and_category_filter(client):
    token = login(client)
    wool = client.get("/api/crafts?q=wool", headers=auth(token))
    assert wool.status_code == 200
    assert len(wool.json()) >= 1
    assert any("kilim" in craft["title"].lower() or "wool" in craft["tags"] for craft in wool.json())

    pottery = client.get("/api/crafts?category=Pottery", headers=auth(token)).json()
    assert len(pottery) >= 1
    assert all(craft["category"] == "Pottery" for craft in pottery)

    silver = client.get("/api/crafts?tag=silver", headers=auth(token)).json()
    assert any(craft["title"] == "Tuareg silver cross" for craft in silver)

    unknown = client.get("/api/crafts?category=Nope", headers=auth(token))
    assert unknown.status_code == 400


def test_favorite_and_report(client):
    token = login(client)
    craft_id = client.get("/api/crafts", headers=auth(token)).json()[0]["id"]

    on = client.post(f"/api/crafts/{craft_id}/favorite", headers=auth(token))
    assert on.status_code == 200
    assert on.json() == {"favorited": True}

    listed = client.get("/api/crafts?favorites=true", headers=auth(token)).json()
    assert [craft["id"] for craft in listed] == [craft_id]
    assert listed[0]["favorited"] is True

    off = client.post(f"/api/crafts/{craft_id}/favorite", headers=auth(token))
    assert off.json() == {"favorited": False}

    report = client.post(
        f"/api/crafts/{craft_id}/reports",
        json={"reason": "Wrong or misleading information", "details": "The size looks wrong."},
        headers=auth(token),
    )
    assert report.status_code == 201, report.text
    mine = client.get("/api/reports", headers=auth(token)).json()
    assert len(mine) == 1
    assert mine[0]["details"] == "The size looks wrong."


def test_logout_makes_the_token_useless(client):
    token = login(client)
    assert client.post("/api/auth/logout", headers=auth(token)).status_code == 204
    assert client.get("/api/auth/me", headers=auth(token)).status_code == 401


def test_status_filter_does_not_apply_to_the_public_feed(client):
    token = login(client)
    response = client.get("/api/crafts?status=draft", headers=auth(token))
    assert response.status_code == 400
