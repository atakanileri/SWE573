"""Admin review of reports.

A logged-in person files a report on a published post (see the craft
routes). These routes are the queue. The check is the same one tag
approval uses: a row in the admins table. Anyone else gets 403.

An open report is a row in `reports`. That table has no status column.
It already exists on the deployed database, and create_all will not add
one. Dismiss deletes the row and leaves the post published. Hide sets
crafts.status to "hidden". That column already exists, because drafts
use it. Restore sets the post back to "published".
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session as DbSession

from app.auth import get_current_user, is_admin
from app.category_fields import delete_category_fields
from app.database import get_db
from app.models import (
    Craft,
    CraftComment,
    CraftDetail,
    CraftImage,
    CraftLocation,
    CraftStory,
    Favorite,
    Report,
    User,
)
from app.parts import delete_parts
from app.schemas import AdminReportOut, ModeratedCraftOut

router = APIRouter(prefix="/api/admin", tags=["admin"])


def _require_admin(db: DbSession, user: User) -> None:
    if not is_admin(db, user):
        raise HTTPException(status_code=403, detail="Only an admin can do that.")


def _report_out(row: Report) -> AdminReportOut:
    craft = row.craft
    reporter = row.reporter
    return AdminReportOut(
        id=row.id,
        craft_id=row.craft_id,
        craft_title=craft.title if craft is not None else "",
        craft_status=craft.status if craft is not None else "",
        reporter_name=reporter.display_name if reporter is not None else "",
        reason=row.reason,
        details=row.details,
        created_at=row.created_at,
    )


def _craft_out(craft: Craft) -> ModeratedCraftOut:
    author = craft.author
    return ModeratedCraftOut(
        id=craft.id,
        title=craft.title,
        status=craft.status,
        author_name=author.display_name if author is not None else "",
    )


def _get_report(db: DbSession, report_id: int) -> Report:
    row = db.get(Report, report_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Report not found.")
    return row


@router.get("/reports", response_model=list[AdminReportOut])
def list_open_reports(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> list[AdminReportOut]:
    """Open reports, newest first.

    Every row here is still waiting. Dismiss and hide delete the row, so
    a resolved report is not in this list. A person who is not an admin
    gets 403.
    """
    _require_admin(db, user)
    rows = db.query(Report).order_by(Report.created_at.desc(), Report.id.desc()).all()
    return [_report_out(row) for row in rows]


@router.post("/reports/{report_id}/dismiss", status_code=204)
def dismiss_report(
    report_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> Response:
    """Drop this report and leave the post published.

    The person who sent it can report the post again afterwards. This
    does not hide the post. Only an admin can call it. A missing report
    is 404.
    """
    _require_admin(db, user)
    report = _get_report(db, report_id)
    db.delete(report)
    db.commit()
    return Response(status_code=204)


@router.post("/reports/{report_id}/hide", response_model=ModeratedCraftOut)
def hide_reported_post(
    report_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> ModeratedCraftOut:
    """Take the reported post out of the feed.

    `crafts.status` becomes `hidden`. No new column is added. Every open
    report on that post is deleted, because the post is no longer public.
    A draft is refused: it is already private. Only an admin can call it.
    """
    _require_admin(db, user)
    report = _get_report(db, report_id)
    craft = db.get(Craft, report.craft_id)
    if craft is None:
        raise HTTPException(status_code=404, detail="Craft not found.")
    if craft.status == "draft":
        raise HTTPException(
            status_code=400,
            detail="A draft is already private, so there is nothing to hide.",
        )
    craft.status = "hidden"
    # Delete the Python objects, not a bulk query. The report we just
    # loaded is one of them, and a bulk delete would fight the session.
    open_reports = db.query(Report).filter(Report.craft_id == craft.id).all()
    for row in open_reports:
        db.delete(row)
    db.commit()
    db.refresh(craft)
    return _craft_out(craft)


@router.get("/hidden", response_model=list[ModeratedCraftOut])
def list_hidden_posts(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> list[ModeratedCraftOut]:
    """Posts an admin has hidden, newest first.

    Restore puts one back in the feed. Delete removes it. A person who
    is not an admin gets 403.
    """
    _require_admin(db, user)
    rows = (
        db.query(Craft)
        .filter(Craft.status == "hidden")
        .order_by(Craft.created_at.desc(), Craft.id.desc())
        .all()
    )
    return [_craft_out(row) for row in rows]


@router.post("/crafts/{craft_id}/restore", response_model=ModeratedCraftOut)
def restore_craft(
    craft_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> ModeratedCraftOut:
    """Put a hidden post back in the feed.

    Status goes from `hidden` back to `published`. A post that is not
    hidden is 400. A missing post is 404. Only an admin can call it.
    The reports that were open when it was hidden are not brought back.
    """
    _require_admin(db, user)
    craft = db.get(Craft, craft_id)
    if craft is None:
        raise HTTPException(status_code=404, detail="Craft not found.")
    if craft.status != "hidden":
        raise HTTPException(status_code=400, detail="That post is not hidden.")
    craft.status = "published"
    db.commit()
    db.refresh(craft)
    return _craft_out(craft)


@router.delete("/crafts/{craft_id}", status_code=204)
def delete_any_craft(
    craft_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> Response:
    """Delete any post, and its photos, favorites, reports, stories and comments.

    This is the admin path. It works on a published post, a draft, or a
    hidden post. The author's own delete stays on DELETE /api/crafts/{id}
    and still refuses someone else's post. Only an admin can call this.
    A missing post is 404.
    """
    _require_admin(db, user)
    craft = db.get(Craft, craft_id)
    if craft is None:
        raise HTTPException(status_code=404, detail="Craft not found.")
    # The location row and the size row both point at this craft.
    # Delete them first, or the database refuses the craft delete.
    detail = db.get(CraftLocation, craft.id)
    if detail is not None:
        db.delete(detail)
    db.query(CraftDetail).filter(CraftDetail.craft_id == craft.id).delete()
    delete_category_fields(db, craft.id)
    db.query(Favorite).filter(Favorite.craft_id == craft.id).delete()
    db.query(Report).filter(Report.craft_id == craft.id).delete()
    db.query(CraftImage).filter(CraftImage.craft_id == craft.id).delete()
    db.query(CraftStory).filter(CraftStory.craft_id == craft.id).delete()
    db.query(CraftComment).filter(CraftComment.craft_id == craft.id).delete()
    delete_parts(db, craft.id)
    db.delete(craft)
    db.commit()
    return Response(status_code=204)
