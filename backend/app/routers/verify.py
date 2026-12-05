"""The page opened from the verification email.

GET /verify-email?token=... marks the account verified and shows a short
page. It is HTML, not JSON, because a mail program opens it.
"""

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session as DbSession

from app.database import get_db
from app.email_verify import confirm

router = APIRouter(tags=["auth"])

# status, title, paragraph. The strings are ours. Nothing from the query is printed.
_PAGES = {
    "ok": (
        200,
        "Email verified",
        "Your email is verified. You can log in.",
    ),
    "expired": (
        400,
        "Link expired",
        "This link has expired. On the login page, choose Resend verification email.",
    ),
    "invalid": (
        400,
        "Link not valid",
        "This link is not valid. It may have already been used.",
    ),
}


def _page(title: str, paragraph: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,600;1,600&family=Outfit:wght@400;500&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/styles.css">
</head>
<body>
  <main class="landing">
    <h2>{title}</h2>
    <p>{paragraph}</p>
    <a class="b pri" href="/">Log in</a>
  </main>
</body>
</html>
"""


@router.get("/verify-email", response_class=HTMLResponse)
def verify_email(
    db: Annotated[DbSession, Depends(get_db)],
    token: str = "",
) -> HTMLResponse:
    status, title, paragraph = _PAGES[confirm(db, token)]
    return HTMLResponse(_page(title, paragraph), status_code=status)
