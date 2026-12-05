"""Email verification.

Register leaves the account unverified. Login is refused until the
one-time link is opened. The link expires in 24 hours. Resend waits a
minute and replaces the token. A user with no email_verifications row
(the seeded demo account, or a row inserted the old way) can still log in.
"""

import logging
from datetime import timedelta

from app import database
from app.auth import hash_password
from app.models import EmailVerification, User, utcnow
from tests.test_api import DEMO_EMAIL, DEMO_PASSWORD, _verification_token, login, register_unverified


def test_register_is_refused_until_the_link_is_opened(client):
    response, raw = register_unverified(client, "flow@example.com", name="Flow")
    assert "24 hours" in response.json()["message"]

    refused = client.post(
        "/api/auth/login",
        json={"email": "flow@example.com", "password": "secret123"},
    )
    assert refused.status_code == 403
    assert "verify" in refused.json()["detail"].lower()

    page = client.get("/verify-email", params={"token": raw})
    assert page.status_code == 200, page.text
    assert "verified" in page.text.lower()
    assert "Log in" in page.text
    assert 'href="/"' in page.text

    # The link works once.
    again = client.get("/verify-email", params={"token": raw})
    assert again.status_code == 400
    assert "not valid" in again.text.lower()

    logged_in = client.post(
        "/api/auth/login",
        json={"email": "flow@example.com", "password": "secret123"},
    )
    assert logged_in.status_code == 200, logged_in.text
    assert logged_in.json()["user"]["email"] == "flow@example.com"


def test_expired_and_invalid_tokens(client):
    _response, raw = register_unverified(client, "late@example.com")
    db = database.SessionLocal()
    try:
        user = db.query(User).filter(User.email == "late@example.com").one()
        row = db.query(EmailVerification).filter(EmailVerification.user_id == user.id).one()
        row.expires_at = utcnow() - timedelta(hours=1)
        db.commit()
    finally:
        db.close()

    expired = client.get("/verify-email", params={"token": raw})
    assert expired.status_code == 400
    assert "expired" in expired.text.lower()

    still = client.post(
        "/api/auth/login",
        json={"email": "late@example.com", "password": "secret123"},
    )
    assert still.status_code == 403

    invalid = client.get("/verify-email", params={"token": "not-a-real-token"})
    assert invalid.status_code == 400
    assert "not valid" in invalid.text.lower()

    missing = client.get("/verify-email")
    assert missing.status_code == 400


def test_resend_waits_a_minute_and_replaces_the_token(client):
    email = "again@example.com"
    _response, first = register_unverified(client, email)

    too_soon = client.post("/api/auth/resend-verification", json={"email": email})
    assert too_soon.status_code == 429
    assert "minute" in too_soon.json()["detail"].lower()

    db = database.SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).one()
        row = db.query(EmailVerification).filter(EmailVerification.user_id == user.id).one()
        row.sent_at = utcnow() - timedelta(minutes=2)
        db.commit()
    finally:
        db.close()

    def call():
        return client.post("/api/auth/resend-verification", json={"email": email})

    resent, second = _verification_token(call)
    assert resent.status_code == 200, resent.text
    assert "sent" in resent.json()["message"].lower()
    assert first != second

    old = client.get("/verify-email", params={"token": first})
    assert old.status_code == 400

    opened = client.get("/verify-email", params={"token": second})
    assert opened.status_code == 200, opened.text
    logged_in = client.post(
        "/api/auth/login",
        json={"email": email, "password": "secret123"},
    )
    assert logged_in.status_code == 200, logged_in.text


def test_resend_rejects_a_missing_or_already_verified_account(client):
    missing = client.post(
        "/api/auth/resend-verification",
        json={"email": "nobody@example.com"},
    )
    assert missing.status_code == 404

    # The seeded account has no verification row, so it counts as verified.
    done = client.post(
        "/api/auth/resend-verification",
        json={"email": DEMO_EMAIL},
    )
    assert done.status_code == 400
    assert "already verified" in done.json()["detail"].lower()


def test_existing_accounts_without_a_row_can_log_in(client):
    token = login(client, DEMO_EMAIL, DEMO_PASSWORD)
    assert token

    db = database.SessionLocal()
    try:
        demo = db.query(User).filter(User.email == DEMO_EMAIL).one()
        assert (
            db.query(EmailVerification)
            .filter(EmailVerification.user_id == demo.id)
            .one_or_none()
            is None
        )
        db.add(
            User(
                email="before@example.com",
                display_name="Before",
                password_hash=hash_password("secret123"),
                email_verified=True,
            )
        )
        db.commit()
    finally:
        db.close()

    response = client.post(
        "/api/auth/login",
        json={"email": "before@example.com", "password": "secret123"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["user"]["display_name"] == "Before"


def test_smtp_password_is_not_logged(monkeypatch, caplog):
    monkeypatch.setenv("SMTP_PASSWORD", "super-secret-mail")
    monkeypatch.delenv("SMTP_HOST", raising=False)
    from app.mail import send_verification_email

    with caplog.at_level(logging.INFO, logger="crafts"):
        assert send_verification_email("person@example.com", "abc") is True
    assert "super-secret-mail" not in caplog.text
    assert "/verify-email?token=abc" in caplog.text
    assert "person@example.com" in caplog.text
