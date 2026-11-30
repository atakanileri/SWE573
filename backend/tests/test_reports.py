"""Report a post, and let an admin review it (issue #16).

A logged-in person can report a published post once while that report
is still open. The demo account is the admin. They can dismiss the
report, or hide the post and later restore or delete it. Anyone else
gets 403 on the admin routes.
"""

from tests.test_api import auth, craft_payload, login, register

REASON = {"reason": "Wrong or misleading information", "details": "The size looks wrong."}


def _published(client, token, title="Reported bowl"):
    created = client.post(
        "/api/crafts",
        json=craft_payload(title=title),
        headers=auth(token),
    )
    assert created.status_code == 201, created.text
    return created.json()["id"]


def test_a_user_can_report_a_published_post_once(client):
    author, _author = register(client, "maker@example.com", name="Maker")
    reporter, _reporter = register(client, "reader@example.com", name="Reader")
    craft_id = _published(client, author)

    report = client.post(
        f"/api/crafts/{craft_id}/reports",
        json=REASON,
        headers=auth(reporter),
    )
    assert report.status_code == 201, report.text
    body = report.json()
    assert body["craft_id"] == craft_id
    assert body["reason"] == REASON["reason"]
    assert body["details"] == REASON["details"]

    mine = client.get("/api/reports", headers=auth(reporter)).json()
    assert len(mine) == 1
    assert mine[0]["id"] == body["id"]

    # One open report per person per post.
    again = client.post(
        f"/api/crafts/{craft_id}/reports",
        json={"reason": "Other", "details": "Saying it a second time."},
        headers=auth(reporter),
    )
    assert again.status_code == 409, again.text
    assert client.get("/api/reports", headers=auth(reporter)).json() == mine

    # Someone else can still report the same post.
    other, _other = register(client, "second@example.com", name="Second")
    second = client.post(
        f"/api/crafts/{craft_id}/reports",
        json={"reason": "Not an indigenous craft", "details": "This looks factory made."},
        headers=auth(other),
    )
    assert second.status_code == 201, second.text


def test_admin_lists_open_reports_and_can_dismiss_one(client):
    author, _author = register(client, "potter@example.com", name="Potter")
    reporter, _reporter = register(client, "viewer@example.com", name="Viewer")
    admin = login(client)
    craft_id = _published(client, author, title="Painted plate")

    created = client.post(
        f"/api/crafts/{craft_id}/reports",
        json=REASON,
        headers=auth(reporter),
    )
    report_id = created.json()["id"]

    queue = client.get("/api/admin/reports", headers=auth(admin))
    assert queue.status_code == 200, queue.text
    assert len(queue.json()) == 1
    row = queue.json()[0]
    assert row["id"] == report_id
    assert row["craft_title"] == "Painted plate"
    assert row["craft_status"] == "published"
    assert row["reporter_name"] == "Viewer"
    assert row["details"] == REASON["details"]

    dismissed = client.post(f"/api/admin/reports/{report_id}/dismiss", headers=auth(admin))
    assert dismissed.status_code == 204, dismissed.text
    assert client.get("/api/admin/reports", headers=auth(admin)).json() == []
    assert client.get("/api/reports", headers=auth(reporter)).json() == []

    # The post stays in the feed, and the same person can report it again.
    feed = client.get("/api/crafts", headers=auth(reporter)).json()
    assert any(craft["id"] == craft_id for craft in feed)
    again = client.post(
        f"/api/crafts/{craft_id}/reports",
        json=REASON,
        headers=auth(reporter),
    )
    assert again.status_code == 201, again.text
    assert len(client.get("/api/admin/reports", headers=auth(admin)).json()) == 1


def test_admin_can_hide_restore_and_delete_a_reported_post(client):
    author, _author = register(client, "weaver@example.com", name="Weaver")
    reporter, _reporter = register(client, "guest@example.com", name="Guest")
    other, _other = register(client, "also@example.com", name="Also")
    admin = login(client)
    craft_id = _published(client, author, title="Hidden kilim")

    first = client.post(
        f"/api/crafts/{craft_id}/reports",
        json=REASON,
        headers=auth(reporter),
    )
    second = client.post(
        f"/api/crafts/{craft_id}/reports",
        json={"reason": "Other", "details": "Please look at this too."},
        headers=auth(other),
    )
    assert first.status_code == 201
    assert second.status_code == 201

    hidden = client.post(
        f"/api/admin/reports/{first.json()['id']}/hide",
        headers=auth(admin),
    )
    assert hidden.status_code == 200, hidden.text
    assert hidden.json()["id"] == craft_id
    assert hidden.json()["status"] == "hidden"
    assert hidden.json()["title"] == "Hidden kilim"

    # Both open reports are resolved, because the post is no longer public.
    assert client.get("/api/admin/reports", headers=auth(admin)).json() == []
    assert client.get("/api/reports", headers=auth(reporter)).json() == []

    feed = client.get("/api/crafts", headers=auth(reporter)).json()
    assert all(craft["id"] != craft_id for craft in feed)
    search = client.get("/api/crafts?q=Hidden%20kilim", headers=auth(reporter)).json()
    assert all(craft["id"] != craft_id for craft in search)
    mine = client.get("/api/crafts?mine=true", headers=auth(author)).json()
    assert all(craft["id"] != craft_id for craft in mine)

    # The author cannot read it or publish it again by editing.
    assert client.get(f"/api/crafts/{craft_id}", headers=auth(author)).status_code == 404
    assert client.put(
        f"/api/crafts/{craft_id}",
        json=craft_payload(title="Hidden kilim"),
        headers=auth(author),
    ).status_code == 404
    assert client.post(
        f"/api/crafts/{craft_id}/reports",
        json=REASON,
        headers=auth(reporter),
    ).status_code == 404

    # An admin can still see it, in the hidden list and by id.
    hidden_list = client.get("/api/admin/hidden", headers=auth(admin))
    assert hidden_list.status_code == 200, hidden_list.text
    assert [row["id"] for row in hidden_list.json()] == [craft_id]
    assert client.get(f"/api/crafts/{craft_id}", headers=auth(admin)).json()["status"] == "hidden"

    restored = client.post(f"/api/admin/crafts/{craft_id}/restore", headers=auth(admin))
    assert restored.status_code == 200, restored.text
    assert restored.json()["status"] == "published"
    assert client.get("/api/admin/hidden", headers=auth(admin)).json() == []
    feed = client.get("/api/crafts", headers=auth(reporter)).json()
    assert any(craft["id"] == craft_id for craft in feed)

    # Restoring a post that is already public is refused.
    assert client.post(
        f"/api/admin/crafts/{craft_id}/restore",
        headers=auth(admin),
    ).status_code == 400

    deleted = client.delete(f"/api/admin/crafts/{craft_id}", headers=auth(admin))
    assert deleted.status_code == 204, deleted.text
    assert client.get(f"/api/crafts/{craft_id}", headers=auth(admin)).status_code == 404
    assert client.get("/api/admin/hidden", headers=auth(admin)).json() == []


def test_a_non_admin_cannot_review_reports(client):
    author, _author = register(client, "owner@example.com", name="Owner")
    stranger, _stranger = register(client, "stranger@example.com", name="Stranger")
    admin = login(client)
    craft_id = _published(client, author, title="Public cup")
    created = client.post(
        f"/api/crafts/{craft_id}/reports",
        json=REASON,
        headers=auth(stranger),
    )
    report_id = created.json()["id"]

    admin_calls = [
        ("GET", "/api/admin/reports"),
        ("GET", "/api/admin/hidden"),
        ("POST", f"/api/admin/reports/{report_id}/dismiss"),
        ("POST", f"/api/admin/reports/{report_id}/hide"),
        ("POST", f"/api/admin/crafts/{craft_id}/restore"),
        ("DELETE", f"/api/admin/crafts/{craft_id}"),
    ]
    for method, path in admin_calls:
        response = client.request(method, path, headers=auth(stranger))
        assert response.status_code == 403, (method, path, response.text)
        missing = client.request(method, path)
        assert missing.status_code == 401, (method, path, missing.text)

    # The report and the post are unchanged.
    assert len(client.get("/api/admin/reports", headers=auth(admin)).json()) == 1
    assert client.get(f"/api/crafts/{craft_id}", headers=auth(stranger)).json()["status"] == "published"

    # The ordinary delete still refuses someone else's post.
    assert client.delete(f"/api/crafts/{craft_id}", headers=auth(stranger)).status_code == 403
