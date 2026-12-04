"""Stories and comments on a published post (issue #28).

Two flat lists. A story is the writer's own experience with the craft,
or a similar one. A comment is an ordinary note. Neither list is the
author's backstory, and neither list has replies. The same rules apply
to both, so each test checks stories and comments.
"""

from tests.test_api import auth, craft_payload, create_published, login, register

KINDS = ("stories", "comments")


def _published(client, token, title="Shared bowl"):
    # A published post needs a photo. create_published saves a draft,
    # uploads one, then publishes. That is the same order as the page.
    return create_published(client, token, title=title).json()


def _add(client, token, craft_id, kind, text):
    return client.post(
        f"/api/crafts/{craft_id}/{kind}",
        json={"body": text},
        headers=auth(token),
    )


def test_a_logged_in_user_can_add_and_list_newest_first(client):
    author, _author = register(client, "maker@example.com", name="Maker")
    reader, _reader = register(client, "reader@example.com", name="Reader")
    craft = _published(client, author)
    craft_id = craft["id"]
    backstory = craft["backstory"]

    for kind in KINDS:
        first = _add(client, author, craft_id, kind, f"First {kind} from the maker.")
        assert first.status_code == 201, first.text
        assert first.json()["author_name"] == "Maker"
        assert first.json()["mine"] is True
        assert first.json()["craft_id"] == craft_id
        assert first.json()["created_at"]

        # The author of the post can add one, and so can anyone else.
        second = _add(client, reader, craft_id, kind, f"Second {kind} from a reader.")
        assert second.status_code == 201, second.text
        assert second.json()["author_name"] == "Reader"
        assert second.json()["mine"] is True

        listed = client.get(f"/api/crafts/{craft_id}/{kind}", headers=auth(author))
        assert listed.status_code == 200, listed.text
        rows = listed.json()
        assert [row["body"] for row in rows] == [
            f"Second {kind} from a reader.",
            f"First {kind} from the maker.",
        ]
        assert rows[0]["author_name"] == "Reader"
        assert rows[0]["mine"] is False
        assert rows[0]["created_at"]
        assert rows[1]["mine"] is True

    # The story is not written into the backstory, and the craft response
    # does not grow a nested list.
    again = client.get(f"/api/crafts/{craft_id}", headers=auth(author))
    assert again.status_code == 200
    assert again.json()["backstory"] == backstory
    assert "stories" not in again.json()
    assert "comments" not in again.json()


def test_the_author_can_delete_their_own_and_not_someone_elses(client):
    author, _author = register(client, "potter@example.com", name="Potter")
    reader, _reader = register(client, "viewer@example.com", name="Viewer")
    craft_id = _published(client, author, title="Painted plate")["id"]

    for kind in KINDS:
        mine = _add(client, reader, craft_id, kind, "Mine to delete.")
        theirs = _add(client, author, craft_id, kind, "Not yours.")
        assert mine.status_code == 201
        assert theirs.status_code == 201
        mine_id = mine.json()["id"]
        their_id = theirs.json()["id"]

        blocked = client.delete(
            f"/api/crafts/{craft_id}/{kind}/{their_id}",
            headers=auth(reader),
        )
        assert blocked.status_code == 403, blocked.text

        # The author of the post is not a moderator. Only the writer, or an admin.
        author_blocked = client.delete(
            f"/api/crafts/{craft_id}/{kind}/{mine_id}",
            headers=auth(author),
        )
        assert author_blocked.status_code == 403, author_blocked.text

        # A story id is not a comment id. The other list does not delete it.
        other = "comments" if kind == "stories" else "stories"
        crossed = client.delete(
            f"/api/crafts/{craft_id}/{other}/{mine_id}",
            headers=auth(reader),
        )
        assert crossed.status_code == 404, crossed.text

        removed = client.delete(
            f"/api/crafts/{craft_id}/{kind}/{mine_id}",
            headers=auth(reader),
        )
        assert removed.status_code == 204, removed.text

        left = client.get(f"/api/crafts/{craft_id}/{kind}", headers=auth(author)).json()
        assert [row["id"] for row in left] == [their_id]
        assert left[0]["body"] == "Not yours."


def test_an_admin_can_delete_any(client):
    author, _author = register(client, "weaver@example.com", name="Weaver")
    admin = login(client)
    craft_id = _published(client, author, title="Hidden kilim")["id"]

    for kind in KINDS:
        created = _add(client, author, craft_id, kind, "Please remove this.")
        assert created.status_code == 201, created.text
        entry_id = created.json()["id"]

        # The admin did not write it, and can still delete it.
        assert created.json()["mine"] is True
        listed_as_admin = client.get(
            f"/api/crafts/{craft_id}/{kind}",
            headers=auth(admin),
        ).json()
        assert listed_as_admin[0]["mine"] is False

        removed = client.delete(
            f"/api/crafts/{craft_id}/{kind}/{entry_id}",
            headers=auth(admin),
        )
        assert removed.status_code == 204, removed.text
        assert client.get(f"/api/crafts/{craft_id}/{kind}", headers=auth(author)).json() == []


def test_anonymous_is_rejected(client):
    author, _author = register(client, "owner@example.com", name="Owner")
    craft_id = _published(client, author)["id"]
    created = _add(client, author, craft_id, "stories", "A story that stays.")
    story_id = created.json()["id"]

    for kind in KINDS:
        assert client.get(f"/api/crafts/{craft_id}/{kind}").status_code == 401
        assert client.post(
            f"/api/crafts/{craft_id}/{kind}",
            json={"body": "No login."},
        ).status_code == 401

    assert client.delete(f"/api/crafts/{craft_id}/stories/{story_id}").status_code == 401
    # The row is still there. A missing token does not delete it.
    still = client.get(f"/api/crafts/{craft_id}/stories", headers=auth(author)).json()
    assert len(still) == 1


def test_empty_text_is_rejected(client):
    author, _author = register(client, "scribe@example.com", name="Scribe")
    craft_id = _published(client, author)["id"]

    for kind in KINDS:
        for payload in ({"body": ""}, {"body": "   "}, {}):
            rejected = client.post(
                f"/api/crafts/{craft_id}/{kind}",
                json=payload,
                headers=auth(author),
            )
            assert rejected.status_code == 422, rejected.text
        assert client.get(f"/api/crafts/{craft_id}/{kind}", headers=auth(author)).json() == []

    # A story can be longer than a comment. The limits are not the same.
    long_story = "a" * 1001
    assert _add(client, author, craft_id, "stories", long_story).status_code == 201
    assert _add(client, author, craft_id, "comments", long_story).status_code == 422
    assert _add(client, author, craft_id, "stories", "s" * 2001).status_code == 422
    assert _add(client, author, craft_id, "comments", "c" * 1001).status_code == 422


def test_only_a_published_post_accepts_them(client):
    author, _author = register(client, "drafter@example.com", name="Drafter")
    draft = client.post(
        "/api/crafts",
        json=craft_payload(title="Still a draft", status="draft"),
        headers=auth(author),
    )
    assert draft.status_code == 201, draft.text
    draft_id = draft.json()["id"]

    for kind in KINDS:
        rejected = _add(client, author, draft_id, kind, "Not on a draft.")
        assert rejected.status_code == 400, rejected.text
        assert client.get(f"/api/crafts/{draft_id}/{kind}", headers=auth(author)).status_code == 400

    missing = _add(client, author, 999999, "comments", "No such post.")
    assert missing.status_code == 404


def test_deleting_the_post_removes_its_stories_and_comments(client):
    author, _author = register(client, "closer@example.com", name="Closer")
    craft_id = _published(client, author, title="Going away")["id"]
    assert _add(client, author, craft_id, "stories", "Remember this.").status_code == 201
    assert _add(client, author, craft_id, "comments", "And this.").status_code == 201

    removed = client.delete(f"/api/crafts/{craft_id}", headers=auth(author))
    assert removed.status_code == 204, removed.text
    assert client.get(f"/api/crafts/{craft_id}/stories", headers=auth(author)).status_code == 404
    assert client.get(f"/api/crafts/{craft_id}/comments", headers=auth(author)).status_code == 404
