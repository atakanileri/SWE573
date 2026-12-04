"""Admin traffic numbers (issue #17, FR-22).

The demo account is the admin and can read visits, new users, and new
published posts. A normal account gets 403. No token gets 401. The demo
counter is a different table and does not change these numbers.
"""

from datetime import datetime, timedelta, timezone

from app import database
from app.auth import hash_password
from app.models import Craft, User, Visit, utcnow
from tests.test_api import auth, craft_payload, create_published, login, register


def _analytics(client, token):
    response = client.get("/api/admin/analytics", headers=auth(token))
    assert response.status_code == 200, response.text
    return response.json()


def test_admin_sees_numbers_and_a_stranger_does_not(client):
    admin = login(client)
    reader, _reader = register(client, "reader@example.com", name="Reader")

    missing = client.get("/api/admin/analytics")
    assert missing.status_code == 401, missing.text

    forbidden = client.get("/api/admin/analytics", headers=auth(reader))
    assert forbidden.status_code == 403, forbidden.text
    assert forbidden.json()["detail"] == "Only an admin can do that."

    # The page is in the HTML, and the menu item starts hidden.
    page = client.get("/")
    assert page.status_code == 200
    assert 'id="vAnalytics"' in page.text
    assert 'id="mAnalytics" class="hide"' in page.text
    assert 'id="analyticsChart"' in page.text

    before = _analytics(client, admin)
    assert before["visits"] == {"total": 0, "last_7_days": 0, "last_30_days": 0}
    assert before["new_users"]["total"] >= 1
    assert before["new_users"]["last_7_days"] == before["new_users"]["total"]
    assert before["new_posts"]["last_7_days"] == before["new_posts"]["total"]

    # The orange counter is not a visit.
    bumped = client.post("/api/counter")
    assert bumped.status_code == 200
    assert bumped.json()["count"] == 1
    assert _analytics(client, admin)["visits"]["total"] == 0

    recorded = client.post("/api/visits", json={"path": "browse"})
    assert recorded.status_code == 204, recorded.text
    # A search string is not stored. The row becomes the generic name.
    junk = client.post("/api/visits", json={"path": "kilim maker in mersin"})
    assert junk.status_code == 204, junk.text
    landing = client.post("/api/visits", json={})
    assert landing.status_code == 204, landing.text

    register(client, "newcomer@example.com", name="Newcomer")
    # A published post needs a photo now. The count is still one new post.
    published = create_published(client, admin, title="Counted bowl")
    assert published.json()["status"] == "published"
    draft = client.post(
        "/api/crafts",
        json=craft_payload(title="Private draft", status="draft", description=""),
        headers=auth(admin),
    )
    assert draft.status_code == 201, draft.text

    after = _analytics(client, admin)
    assert after["visits"] == {"total": 3, "last_7_days": 3, "last_30_days": 3}
    assert after["new_users"]["total"] == before["new_users"]["total"] + 1
    assert after["new_users"]["last_7_days"] == after["new_users"]["total"]
    # The draft is not a published post.
    assert after["new_posts"]["total"] == before["new_posts"]["total"] + 1
    assert after["new_posts"]["last_7_days"] == after["new_posts"]["total"]

    db = database.SessionLocal()
    try:
        paths = sorted(row.path for row in db.query(Visit).all())
    finally:
        db.close()
    assert paths == ["browse", "page", "page"]


def test_windows_skip_old_rows_and_skip_unpublished_posts(client):
    admin = login(client)
    me = client.get("/api/auth/me", headers=auth(admin))
    assert me.status_code == 200, me.text
    author_id = me.json()["id"]
    before = _analytics(client, admin)
    now = utcnow()

    db = database.SessionLocal()
    try:
        db.add(Visit(path="browse", created_at=now - timedelta(days=1)))
        db.add(Visit(path="landing", created_at=now - timedelta(days=10)))
        db.add(Visit(path="page", created_at=now - timedelta(days=40)))
        db.add(
            User(
                email="recent@example.com",
                display_name="Recent",
                password_hash=hash_password("secret123"),
                email_verified=True,
                created_at=now - timedelta(days=10),
            )
        )
        db.add(
            User(
                email="old@example.com",
                display_name="Old",
                password_hash=hash_password("secret123"),
                email_verified=True,
                created_at=now - timedelta(days=40),
            )
        )
        db.add(
            Craft(
                author_id=author_id,
                title="Ten days ago",
                status="published",
                created_at=now - timedelta(days=10),
            )
        )
        db.add(
            Craft(
                author_id=author_id,
                title="Forty days ago",
                status="published",
                created_at=now - timedelta(days=40),
            )
        )
        db.add(
            Craft(
                author_id=author_id,
                title="Hidden today",
                status="hidden",
                created_at=now,
            )
        )
        db.commit()
    finally:
        db.close()

    after = _analytics(client, admin)
    assert after["visits"] == {"total": 3, "last_7_days": 1, "last_30_days": 2}
    assert after["new_users"]["total"] == before["new_users"]["total"] + 2
    assert after["new_users"]["last_7_days"] == before["new_users"]["last_7_days"]
    assert after["new_users"]["last_30_days"] == before["new_users"]["last_30_days"] + 1
    assert after["new_posts"]["total"] == before["new_posts"]["total"] + 2
    assert after["new_posts"]["last_7_days"] == before["new_posts"]["last_7_days"]
    assert after["new_posts"]["last_30_days"] == before["new_posts"]["last_30_days"] + 1


def _noon(day):
    return datetime(day.year, day.month, day.day, 12, tzinfo=timezone.utc)


def test_daily_series_includes_quiet_days_and_is_admin_only(client):
    admin = login(client)
    reader, _reader = register(client, "reader@example.com", name="Reader")
    me = client.get("/api/auth/me", headers=auth(admin))
    assert me.status_code == 200, me.text
    author_id = me.json()["id"]

    missing = client.get("/api/admin/analytics")
    assert missing.status_code == 401
    assert "days" not in missing.json()

    forbidden = client.get("/api/admin/analytics", headers=auth(reader))
    assert forbidden.status_code == 403
    assert "days" not in forbidden.json()

    before = _analytics(client, admin)
    days = before["days"]
    assert len(days) == 30
    today = utcnow().date()
    assert days[0]["date"] == (today - timedelta(days=29)).isoformat()
    assert days[-1]["date"] == today.isoformat()
    for index in range(1, 30):
        previous = datetime.fromisoformat(days[index - 1]["date"]).date()
        current = datetime.fromisoformat(days[index]["date"]).date()
        assert current - previous == timedelta(days=1)

    by_date = {row["date"]: row for row in days}
    quiet = (today - timedelta(days=20)).isoformat()
    assert by_date[quiet] == {"date": quiet, "visits": 0, "new_users": 0, "new_posts": 0}

    target = today - timedelta(days=15)
    outside = today - timedelta(days=40)
    db = database.SessionLocal()
    try:
        stamp = _noon(target)
        db.add(Visit(path="browse", created_at=stamp))
        db.add(Visit(path="post", created_at=stamp))
        db.add(Visit(path="page", created_at=_noon(outside)))
        db.add(
            User(
                email="chart@example.com",
                display_name="Chart",
                password_hash=hash_password("secret123"),
                email_verified=True,
                created_at=stamp,
            )
        )
        db.add(
            Craft(
                author_id=author_id,
                title="Counted that day",
                status="published",
                created_at=stamp,
            )
        )
        db.add(
            Craft(
                author_id=author_id,
                title="Draft that day",
                status="draft",
                created_at=stamp,
            )
        )
        db.add(
            Craft(
                author_id=author_id,
                title="Hidden that day",
                status="hidden",
                created_at=stamp,
            )
        )
        db.commit()
    finally:
        db.close()

    after = _analytics(client, admin)
    assert len(after["days"]) == 30
    after_by_date = {row["date"]: row for row in after["days"]}
    assert outside.isoformat() not in after_by_date
    row = after_by_date[target.isoformat()]
    earlier = by_date[target.isoformat()]
    assert row["visits"] == earlier["visits"] + 2
    assert row["new_users"] == earlier["new_users"] + 1
    assert row["new_posts"] == earlier["new_posts"] + 1
    assert after_by_date[quiet] == by_date[quiet]
    assert sum(item["visits"] for item in after["days"]) == sum(
        item["visits"] for item in days
    ) + 2
