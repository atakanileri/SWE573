"""Traffic numbers for an admin (FR-22).

POST /api/visits writes one row per page view. The row is a short page
name and a timestamp. It does not store an IP address or a user id.
GET /api/admin/analytics reads the totals. Anyone who is not an admin
gets 403. A missing token gets 401.

The old counter table is the demo button. These routes do not read it.
`visits` is a new table, so create_all adds it on the running database.
"""

from datetime import date, datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session as DbSession

from app.auth import get_current_user, is_admin
from app.database import get_db
from app.models import Craft, User, Visit, utcnow
from app.schemas import AnalyticsOut, CountWindow, DayCount, VisitIn

# Points on the graph: today and the 29 UTC dates before it.
CHART_DAYS = 30

router = APIRouter(tags=["analytics"])

# The page only sends these. Anything else is stored as "page", so a
# search box or a long URL is not written into the table.
PAGE_NAMES = {
    "landing",
    "browse",
    "post",
    "mine",
    "drafts",
    "favorites",
    "form",
    "proposals",
    "reports",
    "analytics",
    "page",
}


def _require_admin(db: DbSession, user: User) -> None:
    if not is_admin(db, user):
        raise HTTPException(status_code=403, detail="Only an admin can do that.")


def _as_utc(value: datetime) -> datetime:
    # SQLite hands back a naive datetime. Postgres keeps the timezone.
    # Counting in Python makes the two match.
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def _counts(times: list[datetime], now: datetime) -> CountWindow:
    last_7 = now - timedelta(days=7)
    last_30 = now - timedelta(days=30)
    stamps = [_as_utc(value) for value in times]
    return CountWindow(
        total=len(stamps),
        last_7_days=sum(1 for stamp in stamps if stamp >= last_7),
        last_30_days=sum(1 for stamp in stamps if stamp >= last_30),
    )


def _per_day(times: list[datetime], days: list[date]) -> dict[date, int]:
    counts = {day: 0 for day in days}
    for value in times:
        day = _as_utc(value).date()
        if day in counts:
            counts[day] += 1
    return counts


def _daily(
    visit_times: list[datetime],
    user_times: list[datetime],
    post_times: list[datetime],
    now: datetime,
) -> list[DayCount]:
    """Thirty UTC dates ending today. A date with no rows is still a point."""
    today = _as_utc(now).date()
    days = [today - timedelta(days=offset) for offset in range(CHART_DAYS - 1, -1, -1)]
    visits = _per_day(visit_times, days)
    users = _per_day(user_times, days)
    posts = _per_day(post_times, days)
    return [
        DayCount(
            date=day.isoformat(),
            visits=visits[day],
            new_users=users[day],
            new_posts=posts[day],
        )
        for day in days
    ]


def _page_name(path: str) -> str:
    name = path.strip().lower()
    if name in PAGE_NAMES:
        return name
    return "page"


@router.post("/api/visits", status_code=204)
def record_visit(
    body: VisitIn,
    db: Annotated[DbSession, Depends(get_db)],
) -> Response:
    """Store one page view.

    Login is not required. The landing page is a visit too. The body is
    `{ "path": "browse" }` or another short name from the page. A name
    that is not on the list is saved as `page`.
    """
    db.add(Visit(path=_page_name(body.path), created_at=utcnow()))
    db.commit()
    return Response(status_code=204)


@router.get("/api/admin/analytics", response_model=AnalyticsOut)
def read_analytics(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> AnalyticsOut:
    """Visits, new users, and new published posts.

    Each block is a total, the last 7 days, and the last 30 days. `days`
    is one object per UTC date for the last 30 dates, oldest first. A
    quiet day is included with zeros. A new post is a craft with status
    `published`. Drafts and hidden posts are not counted. Only an admin
    can call this.
    """
    _require_admin(db, user)
    now = utcnow()
    visit_times = [row[0] for row in db.query(Visit.created_at).all()]
    user_times = [row[0] for row in db.query(User.created_at).all()]
    post_times = [
        row[0]
        for row in db.query(Craft.created_at).filter(Craft.status == "published").all()
    ]
    return AnalyticsOut(
        visits=_counts(visit_times, now),
        new_users=_counts(user_times, now),
        new_posts=_counts(post_times, now),
        days=_daily(visit_times, user_times, post_times, now),
    )
