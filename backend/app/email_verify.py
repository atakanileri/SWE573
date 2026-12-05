"""One-time email verification.

A new account gets one row in email_verifications. The message contains
a random token. The database stores the SHA-256 of that token, not the
token itself. Opening the link sets verified_at and clears the hash, so
the same link does not work twice.

A user with no row was created before this table (sample data, the admin,
or an earlier registration). That person can log in. See
docs/adr/017-email-verification.md.
"""

import hashlib
import hmac
import secrets
from datetime import timedelta, timezone

from sqlalchemy.orm import Session as DbSession

from app.mail import send_verification_email
from app.models import EmailVerification, User, utcnow

TOKEN_HOURS = 24
RESEND_WAIT = timedelta(minutes=1)

READY_MESSAGE = "Check your email for a verification link. It expires in 24 hours."
RESEND_MESSAGE = "A new verification email was sent."
ALREADY_MESSAGE = "This email is already verified. You can log in."
MISSING_MESSAGE = "No account with that email."
WAIT_MESSAGE = "Please wait a minute before asking for another verification email."
UNVERIFIED_MESSAGE = "Please verify your email before logging in."


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _aware(moment):
    # SQLite gives back a naive datetime even when we stored one with a timezone.
    if moment.tzinfo is None:
        return moment.replace(tzinfo=timezone.utc)
    return moment


def row_for_user(db: DbSession, user_id: int) -> EmailVerification | None:
    return (
        db.query(EmailVerification)
        .filter(EmailVerification.user_id == user_id)
        .one_or_none()
    )


def is_verified(db: DbSession, user: User) -> bool:
    """True when this person may log in.

    No row means the account predates this check. A row counts only
    after verified_at is set.
    """
    row = row_for_user(db, user.id)
    if row is None:
        return True
    return row.verified_at is not None


def _new_token() -> str:
    return secrets.token_urlsafe(32)


def _deliver(email: str, token: str, ready: str) -> str:
    if send_verification_email(email, token):
        return ready
    return (
        "The verification email could not be sent. "
        "Use Resend verification email on the login page."
    )


def start_verification(db: DbSession, user: User) -> str:
    """Save a pending row and send or log the link. The caller has flushed the user."""
    token = _new_token()
    now = utcnow()
    db.add(
        EmailVerification(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=now + timedelta(hours=TOKEN_HOURS),
            verified_at=None,
            sent_at=now,
        )
    )
    db.commit()
    return _deliver(user.email, token, READY_MESSAGE)


def confirm(db: DbSession, token: str) -> str:
    """Mark the account verified.

    Returns "ok", "expired", or "invalid".
    """
    token = (token or "").strip()
    if not token or len(token) > 200:
        return "invalid"
    digest = hash_token(token)
    row = (
        db.query(EmailVerification)
        .filter(EmailVerification.token_hash == digest)
        .one_or_none()
    )
    if row is None or not row.token_hash:
        return "invalid"
    if not hmac.compare_digest(row.token_hash, digest):
        return "invalid"
    if _aware(row.expires_at) < utcnow():
        return "expired"
    row.verified_at = utcnow()
    # Clearing the hash makes this link one-time. A second open will not find it.
    row.token_hash = ""
    user = db.get(User, row.user_id)
    if user is not None:
        user.email_verified = True
    db.commit()
    return "ok"


def resend(db: DbSession, email: str) -> tuple[int, str]:
    """Send a fresh link for an account that is still waiting.

    Returns an HTTP status and a sentence. Once a minute. A new token
    replaces the old one, so the previous link stops working.
    """
    email = email.strip().lower()
    user = db.query(User).filter(User.email == email).one_or_none()
    if user is None:
        return 404, MISSING_MESSAGE
    row = row_for_user(db, user.id)
    if row is None or row.verified_at is not None:
        return 400, ALREADY_MESSAGE
    if utcnow() - _aware(row.sent_at) < RESEND_WAIT:
        return 429, WAIT_MESSAGE
    token = _new_token()
    now = utcnow()
    row.token_hash = hash_token(token)
    row.expires_at = now + timedelta(hours=TOKEN_HOURS)
    row.sent_at = now
    db.commit()
    return 200, _deliver(user.email, token, RESEND_MESSAGE)
