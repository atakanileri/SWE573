"""Send a verification email, or log the link when SMTP is not set.

The variables are SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD,
SMTP_FROM, and APP_BASE_URL. Port 587 uses STARTTLS.

If SMTP_HOST is missing, nothing is sent. The link is written to the
log so a local run and the tests can open it. The password is never
written to the log.
"""

import logging
import os
import smtplib
from email.message import EmailMessage

logger = logging.getLogger("crafts")


def base_url() -> str:
    raw = os.environ.get("APP_BASE_URL", "").strip().rstrip("/")
    return raw or "http://127.0.0.1:8000"


def verification_link(token: str) -> str:
    return f"{base_url()}/verify-email?token={token}"


def send_verification_email(to_email: str, token: str) -> bool:
    """Return True when the link was sent or logged.

    Return False when SMTP is configured and the send failed. The
    account is still created. The person can use resend.
    """
    link = verification_link(token)
    host = os.environ.get("SMTP_HOST", "").strip()
    if not host:
        logger.info("Verification link for %s: %s", to_email, link)
        return True

    port_text = os.environ.get("SMTP_PORT", "587").strip() or "587"
    try:
        port = int(port_text)
    except ValueError:
        logger.error("SMTP_PORT is not a number, so the verification email was not sent.")
        return False

    user = os.environ.get("SMTP_USER", "").strip()
    password = os.environ.get("SMTP_PASSWORD", "")
    sender = os.environ.get("SMTP_FROM", "").strip() or user
    if not sender:
        logger.error("SMTP_FROM is empty, so the verification email was not sent.")
        return False

    message = EmailMessage()
    message["Subject"] = "Verify your email for Indigenous Crafts"
    message["From"] = sender
    message["To"] = to_email
    message.set_content(
        "Open this link to verify your email. It works once and expires in 24 hours.\n\n"
        f"{link}\n\n"
        "If you did not create an account, you can ignore this message.\n"
    )

    try:
        with smtplib.SMTP(host, port, timeout=20) as smtp:
            # STARTTLS on 587. ehlo again because the session restarts
            # after the upgrade. login reads SMTP_PASSWORD and does not log it.
            smtp.starttls()
            smtp.ehlo()
            if user:
                smtp.login(user, password)
            smtp.send_message(message)
    except OSError:
        logger.exception("Could not send the verification email to %s", to_email)
        return False
    return True
