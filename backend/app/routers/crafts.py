"""Craft posts: the feed, one post, create, update, delete, favorite, report.

Drafts are a status on the same table, not a second table. A draft is
returned only to its author. The public feed, search, and the category and
tag chips only see published posts. Publishing checks the fields the
requirements treat as mandatory (including a location, a size of height
and width or a diameter, and at least one uploaded photo). image_url is
still accepted. It is only a display fallback for a post that has no row
in craft_images.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import Text, cast, exists, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DbSession

from app.auth import get_current_user, is_admin
from app.category_fields import (
    catalog_public,
    category_field_errors,
    delete_category_fields,
    fields_out,
    save_category_fields,
)
from app.craft_details import format_dimensions, publish_dimension_errors, youtube_video_id
from app.database import get_db
from app.images import image_outs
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
from app.parts import delete_parts, part_outs, replace_parts
from app.schemas import (
    CategoryFieldOut,
    CategoryFieldSpec,
    CraftIn,
    CraftOut,
    FavoriteOut,
    ReportIn,
    ReportOut,
)
from app.vocabulary import KIND_CATEGORY, KIND_TAG, official_names

router = APIRouter(prefix="/api", tags=["crafts"])


def _favorite_ids(db: DbSession, user_id: int) -> set[int]:
    rows = db.query(Favorite.craft_id).filter(Favorite.user_id == user_id).all()
    return {row[0] for row in rows}


def location_for_viewer(craft: Craft, owner: bool) -> dict:
    """What this person is allowed to see of the map.

    An area hides the exact point from everyone except the author, so
    latitude and longitude are empty for them. The circle still needs a
    center, so circle_latitude and circle_longitude carry that center and
    the page draws a disk, not a marker. A pin returns the point and no
    circle. A post with coordinates and no craft_locations row is a pin:
    those rows were saved before this table existed.
    """
    detail = craft.location_detail
    lat = craft.latitude
    lng = craft.longitude
    if detail is not None and detail.mode == "area":
        hide_point = not owner
        return {
            "location_mode": "area",
            "radius_km": detail.radius_km,
            "latitude": None if hide_point else lat,
            "longitude": None if hide_point else lng,
            "circle_latitude": lat,
            "circle_longitude": lng,
        }
    # A stored pin, or older coordinates with no row yet.
    mode = None
    if (detail is not None and detail.mode == "pin") or (lat is not None and lng is not None):
        mode = "pin"
    return {
        "location_mode": mode,
        "radius_km": None,
        "latitude": lat,
        "longitude": lng,
        "circle_latitude": None,
        "circle_longitude": None,
    }


def measurements(craft: Craft) -> dict:
    """Structured fields, or blanks when this post has no detail row.

    A seeded post, and any post saved before craft_details existed, has
    no row. The page then shows craft.dimensions, the old text.
    """
    detail = craft.detail
    if detail is None:
        return {
            "height": None,
            "width": None,
            "depth": None,
            "diameter": None,
            "unit": "",
            "pattern": "",
            "youtube_url": "",
            "youtube_id": "",
        }
    url = detail.youtube_url or ""
    return {
        "height": detail.height,
        "width": detail.width,
        "depth": detail.depth,
        "diameter": detail.diameter,
        "unit": detail.unit or "",
        "pattern": detail.pattern or "",
        "youtube_url": url,
        "youtube_id": youtube_video_id(url) or "",
    }


def to_out(craft: Craft, favorited: bool, owner: bool) -> CraftOut:
    location = location_for_viewer(craft, owner)
    measured = measurements(craft)
    return CraftOut(
        id=craft.id,
        title=craft.title,
        description=craft.description or "",
        image_url=craft.image_url or "",
        images=image_outs(craft),
        category=craft.category or "",
        category_fields=[CategoryFieldOut(**row) for row in fields_out(craft)],
        tags=list(craft.tags or []),
        dimensions=craft.dimensions or "",
        height=measured["height"],
        width=measured["width"],
        depth=measured["depth"],
        diameter=measured["diameter"],
        unit=measured["unit"],
        pattern=measured["pattern"],
        youtube_url=measured["youtube_url"],
        youtube_id=measured["youtube_id"],
        colors=craft.colors or "",
        tools=craft.tools or "",
        backstory=craft.backstory or "",
        note=craft.note or "",
        location_text=craft.location_text or "",
        latitude=location["latitude"],
        longitude=location["longitude"],
        location_mode=location["location_mode"],
        radius_km=location["radius_km"],
        circle_latitude=location["circle_latitude"],
        circle_longitude=location["circle_longitude"],
        parts=part_outs(craft),
        status=craft.status,
        card_height=craft.card_height or 240,
        author_name=craft.author.display_name,
        owner=owner,
        favorited=favorited,
        created_at=craft.created_at,
    )


def location_errors(body: CraftIn) -> list[str]:
    """Pin and area are optional. If one is set, it has to be complete.

    Publishing still only requires the place name. That check is in
    check_rules. No mode and no radius is the older request: coordinates,
    if any, stay on the craft and are shown as a pin.
    """
    errors: list[str] = []
    has_point = body.latitude is not None and body.longitude is not None
    if body.location_mode is None:
        if body.radius_km is not None:
            errors.append('A radius is only for an area. Set location_mode to "area".')
        return errors
    if body.location_mode == "pin":
        if not has_point:
            errors.append("A pin needs a latitude and a longitude.")
        if body.radius_km is not None:
            errors.append("A pin does not take a radius. Leave radius_km empty.")
        return errors
    if not has_point:
        errors.append("An area needs a center: latitude and longitude.")
    if body.radius_km is None:
        errors.append("An area needs a radius between 1 and 50 km.")
    return errors


def check_rules(body: CraftIn, db: DbSession, craft_id: int | None = None) -> None:
    """Server-side checks. The form checks too, but the API is the real gate.

    A pending or rejected name is not official, so it cannot be saved on a
    post. The person proposes it first, and an admin approves it.

    A published post needs at least one uploaded photo (FR-23). craft_id
    is the row being updated. A brand-new publish has no photos yet,
    because the files are uploaded after the row exists, so that create
    is rejected until the page saves a draft, uploads, and publishes.
    """
    errors: list[str] = location_errors(body)
    # Optional. A bad key is rejected. An empty object is not an error,
    # on a draft or on a published post.
    errors.extend(category_field_errors(body.category, body.category_fields))
    categories = official_names(db, KIND_CATEGORY)
    tags = official_names(db, KIND_TAG)
    if not body.title:
        errors.append("Title is required.")
    if body.category and body.category not in categories:
        errors.append(f"'{body.category}' is not an official category.")
    for tag in body.tags:
        if tag not in tags:
            errors.append(f"'{tag}' is not an official tag.")
    if body.status == "published":
        if not body.description:
            errors.append("Description is required to publish.")
        if not body.category:
            errors.append("Pick a category before publishing.")
        if not body.tags:
            errors.append("Pick at least one tag before publishing.")
        errors.extend(
            publish_dimension_errors(body.height, body.width, body.diameter, body.unit)
        )
        if not body.colors:
            errors.append("Colors are required to publish.")
        if not body.tools:
            errors.append("Tools are required to publish.")
        if not body.backstory:
            errors.append("Backstory is required to publish.")
        if not body.location_text:
            errors.append("A location is required to publish.")
        photo_count = 0
        if craft_id is not None:
            photo_count = db.query(CraftImage.id).filter(CraftImage.craft_id == craft_id).count()
        if photo_count < 1:
            errors.append("At least one photo is required to publish.")
    if errors:
        raise HTTPException(status_code=422, detail=errors)


def apply_fields(craft: Craft, body: CraftIn) -> None:
    craft.title = body.title
    craft.description = body.description
    craft.image_url = body.image_url
    craft.category = body.category
    craft.tags = body.tags
    apply_details(craft, body)
    craft.colors = body.colors
    craft.tools = body.tools
    craft.backstory = body.backstory
    craft.note = body.note
    craft.location_text = body.location_text
    craft.latitude = body.latitude
    craft.longitude = body.longitude
    craft.status = body.status


def save_location_detail(db: DbSession, craft: Craft, body: CraftIn) -> None:
    """Write the pin-or-area row. The coordinates stay on the craft.

    No mode means no row. The craft has to be flushed first on create,
    so craft.id exists. A radius is stored only for an area.
    """
    existing = db.get(CraftLocation, craft.id)
    if body.location_mode is None:
        if existing is not None:
            db.delete(existing)
        return
    radius = body.radius_km if body.location_mode == "area" else None
    if existing is None:
        db.add(CraftLocation(craft_id=craft.id, mode=body.location_mode, radius_km=radius))
        return
    existing.mode = body.location_mode
    existing.radius_km = radius


def remove_location_detail(db: DbSession, craft_id: int) -> None:
    """Drop the map row before the craft row.

    The location row points at the craft. The database will not delete
    the craft while that row is still there. Favorites and reports are
    removed the same way, in the delete route.
    """
    detail = db.get(CraftLocation, craft_id)
    if detail is not None:
        db.delete(detail)


def apply_details(craft: Craft, body: CraftIn) -> None:
    """Save the detail row, and a short size string on the old column.

    A post from before this table may have only the text column. If this
    save does not send a size, a pattern, or a video, that text is left
    alone. Once a detail row exists, sending the fields empty clears it.
    """
    has_input = any(
        value is not None for value in (body.height, body.width, body.depth, body.diameter)
    ) or bool(body.unit or body.pattern or body.youtube_url)
    if craft.detail is None and not has_input:
        return
    if craft.detail is None:
        craft.detail = CraftDetail()
    detail = craft.detail
    detail.height = body.height
    detail.width = body.width
    detail.depth = body.depth
    detail.diameter = body.diameter
    detail.unit = body.unit
    detail.pattern = body.pattern
    detail.youtube_url = body.youtube_url
    craft.dimensions = format_dimensions(
        body.height, body.width, body.depth, body.diameter, body.unit
    )


def is_search_or_filter(q: str | None, category: str | None, tag: str | None) -> bool:
    """True for the search box or a category/tag chip.

    Those look at published posts. The draft list is a different request
    (mine=true and status=draft). That list can use the same filters, and
    it is still only the caller's drafts.
    """
    if category or tag:
        return True
    return bool(q and q.strip())


def _like(term: str) -> str:
    # Escape LIKE wildcards so a search for "%" doesn't match everything.
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped.lower()}%"


def can_see(db: DbSession, craft: Craft, user: User) -> bool:
    """Drafts are only for the author. Hidden posts are only for an admin.

    A hidden post uses the status column that was already on crafts. It is
    not a new column. See docs/adr/009-reports.md.
    """
    if craft.status == "draft" and craft.author_id != user.id:
        return False
    if craft.status == "hidden" and not is_admin(db, user):
        return False
    return True


def visible_craft(db: DbSession, craft_id: int, user: User) -> Craft:
    craft = db.get(Craft, craft_id)
    if craft is None or not can_see(db, craft, user):
        # Same answer as a missing post, so drafts and hidden posts don't leak.
        raise HTTPException(status_code=404, detail="Craft not found.")
    return craft


@router.get("/categories", response_model=list[str])
def categories(
    _user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> list[str]:
    """Official categories. Pending proposals are not included."""
    return official_names(db, KIND_CATEGORY)


@router.get("/tags", response_model=list[str])
def tags(
    _user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> list[str]:
    """Official tags. Pending proposals are not included."""
    return official_names(db, KIND_TAG)


@router.get("/category-fields", response_model=dict[str, list[CategoryFieldSpec]])
def category_fields(
    _user: Annotated[User, Depends(get_current_user)],
) -> dict[str, list[dict]]:
    """Dropdowns for each category that has extra fields.

    The form asks for this when a craft is opened, then shows only the
    list for the category the person picked. Other is the last option.
    Metalwork is included. It appears on the form only after that name
    is an official category and the person picks it.
    """
    return catalog_public()


@router.get("/crafts", response_model=list[CraftOut])
def list_crafts(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
    q: str | None = None,
    category: str | None = None,
    tag: str | None = None,
    mine: bool = False,
    favorites: bool = False,
    status: str | None = None,
) -> list[CraftOut]:
    """Published posts, newest first.

    `q`, `category` and `tag` only match published posts. The one exception
    is the caller's own draft list: `mine=true` and `status=draft`, which
    may also be narrowed with those filters. `status=draft` without
    `mine=true` is a 400. `mine=true` on its own returns that user's
    published posts and drafts. A hidden post is left out of every one of
    these lists. An admin sees those on GET /api/admin/hidden.
    """
    query = db.query(Craft).join(User, Craft.author_id == User.id)

    if favorites:
        query = query.join(
            Favorite, (Favorite.craft_id == Craft.id) & (Favorite.user_id == user.id)
        ).filter(Craft.status == "published")
    elif mine:
        # My posts, or my drafts when status=draft. Never someone else's.
        query = query.filter(Craft.author_id == user.id)
        if status:
            if status not in ("published", "draft"):
                raise HTTPException(status_code=400, detail="Status must be published or draft.")
            query = query.filter(Craft.status == status)
        elif is_search_or_filter(q, category, tag):
            # Search and the chips are not the draft list. A draft shows up
            # here only when status=draft was asked for explicitly.
            query = query.filter(Craft.status == "published")
        else:
            # Hidden posts are not in the author's list. An admin restores
            # them from the reports page.
            query = query.filter(Craft.status != "hidden")
    else:
        if status:
            raise HTTPException(
                status_code=400,
                detail="You can only filter by status on your own posts (pass mine=true).",
            )
        query = query.filter(Craft.status == "published")

    if category:
        if category not in official_names(db, KIND_CATEGORY):
            raise HTTPException(status_code=400, detail="Unknown category.")
        query = query.filter(Craft.category == category)
    if tag:
        tag = tag.strip().lower().lstrip("#")
        if tag not in official_names(db, KIND_TAG):
            raise HTTPException(status_code=400, detail="Unknown tag.")
        # Text, not String. Postgres rejects CAST(json AS VARCHAR).
        # SQLite accepts CAST(... AS TEXT), which is what this compiles to.
        query = query.filter(cast(Craft.tags, Text).like(f'%"{tag}"%'))
    if q and q.strip():
        pattern = _like(q.strip()[:100])
        # dimensions is the short size line, including posts that only have
        # the old text. colors is the same text column: a name, or a name
        # plus a hex such as "clay #c2755a". pattern is on the detail row,
        # so it is a separate lookup and does not duplicate crafts in the list.
        pattern_text = exists().where(
            CraftDetail.craft_id == Craft.id,
            CraftDetail.pattern.ilike(pattern, escape="\\"),
        )
        query = query.filter(
            or_(
                Craft.title.ilike(pattern, escape="\\"),
                Craft.description.ilike(pattern, escape="\\"),
                Craft.location_text.ilike(pattern, escape="\\"),
                Craft.backstory.ilike(pattern, escape="\\"),
                Craft.category.ilike(pattern, escape="\\"),
                Craft.dimensions.ilike(pattern, escape="\\"),
                Craft.colors.ilike(pattern, escape="\\"),
                cast(Craft.tags, Text).ilike(pattern, escape="\\"),
                User.display_name.ilike(pattern, escape="\\"),
                pattern_text,
            )
        )

    crafts = query.order_by(Craft.created_at.desc(), Craft.id.desc()).limit(200).all()
    fav_ids = _favorite_ids(db, user.id)
    return [to_out(craft, craft.id in fav_ids, craft.author_id == user.id) for craft in crafts]


@router.get("/crafts/{craft_id}", response_model=CraftOut)
def get_craft(
    craft_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> CraftOut:
    """One post.

    Someone else's draft is a 404, the same as a missing post. A hidden
    post is a 404 too, unless the caller is an admin.
    """
    craft = visible_craft(db, craft_id, user)
    return to_out(craft, craft.id in _favorite_ids(db, user.id), craft.author_id == user.id)


@router.post("/crafts", response_model=CraftOut, status_code=201)
def create_craft(
    body: CraftIn,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> CraftOut:
    """Create a post.

    `status=draft` saves an unfinished post. A draft only needs a title.
    `status=published` (the default) checks the required fields, including
    a location and at least one photo already stored on this post. Upload
    photos onto a draft, then publish. A new draft is visible only to
    the author.
    """
    check_rules(body, db)
    craft = Craft(author_id=user.id, card_height=240)
    apply_fields(craft, body)
    db.add(craft)
    # The location row uses the craft id, so the craft has to be inserted first.
    db.flush()
    save_location_detail(db, craft, body)
    replace_parts(db, craft, body.parts)
    save_category_fields(db, craft, body.category, body.category_fields)
    db.commit()
    db.refresh(craft)
    return to_out(craft, False, True)


@router.put("/crafts/{craft_id}", response_model=CraftOut)
def update_craft(
    craft_id: int,
    body: CraftIn,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> CraftOut:
    """Replace one of your posts.

    Sending `status=published` is how a draft goes live. The required
    fields are checked first. If that check fails, the saved draft is
    left unchanged. Only the author can update. Someone else's draft is
    a 404. A hidden post cannot be edited back to published; an admin
    restores it with POST /api/admin/crafts/{id}/restore.
    """
    craft = db.get(Craft, craft_id)
    if craft is None or not can_see(db, craft, user):
        raise HTTPException(status_code=404, detail="Craft not found.")
    if craft.status == "hidden":
        # The author (and a PUT from an admin) must not un-hide it. Restore
        # is POST /api/admin/crafts/{id}/restore.
        raise HTTPException(
            status_code=400,
            detail="A hidden post stays hidden until an admin restores it.",
        )
    if craft.author_id != user.id:
        raise HTTPException(status_code=403, detail="You can only change your own posts.")
    # Check before writing. A rejected publish must leave the draft as it was.
    check_rules(body, db, craft.id)
    apply_fields(craft, body)
    save_location_detail(db, craft, body)
    replace_parts(db, craft, body.parts)
    save_category_fields(db, craft, body.category, body.category_fields)
    db.commit()
    db.refresh(craft)
    return to_out(craft, craft.id in _favorite_ids(db, user.id), True)


@router.delete("/crafts/{craft_id}", status_code=204)
def delete_craft(
    craft_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> Response:
    """Delete one of your posts, and its photos, favorites, reports, stories and comments.

    Someone else's post is 403. Someone else's draft is 404. A hidden
    post is 404 unless the caller is an admin, and this route still will
    not delete it. An admin deletes any post with
    DELETE /api/admin/crafts/{id}.
    """
    craft = db.get(Craft, craft_id)
    if craft is None or not can_see(db, craft, user):
        raise HTTPException(status_code=404, detail="Craft not found.")
    if craft.status == "hidden":
        raise HTTPException(
            status_code=400,
            detail="An admin deletes a hidden post from the reports page.",
        )
    if craft.author_id != user.id:
        raise HTTPException(status_code=403, detail="You can only delete your own posts.")
    remove_location_detail(db, craft.id)
    delete_category_fields(db, craft.id)
    db.query(CraftDetail).filter(CraftDetail.craft_id == craft.id).delete()
    db.query(Favorite).filter(Favorite.craft_id == craft.id).delete()
    db.query(Report).filter(Report.craft_id == craft.id).delete()
    db.query(CraftImage).filter(CraftImage.craft_id == craft.id).delete()
    db.query(CraftStory).filter(CraftStory.craft_id == craft.id).delete()
    db.query(CraftComment).filter(CraftComment.craft_id == craft.id).delete()
    delete_parts(db, craft.id)
    db.delete(craft)
    db.commit()
    return Response(status_code=204)


@router.post("/crafts/{craft_id}/favorite", response_model=FavoriteOut)
def toggle_favorite(
    craft_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> FavoriteOut:
    """Favorite a published post, or remove it if it is already a favorite.

    Drafts and hidden posts are not in the feed, so they cannot be
    favorited.
    """
    craft = visible_craft(db, craft_id, user)
    if craft.status == "draft":
        raise HTTPException(status_code=400, detail="Drafts can't be favorited.")
    if craft.status != "published":
        raise HTTPException(status_code=400, detail="Only a published post can be favorited.")
    existing = (
        db.query(Favorite)
        .filter(Favorite.user_id == user.id, Favorite.craft_id == craft.id)
        .one_or_none()
    )
    if existing is None:
        db.add(Favorite(user_id=user.id, craft_id=craft.id))
        favorited = True
    else:
        db.delete(existing)
        favorited = False
    db.commit()
    return FavoriteOut(favorited=favorited)


@router.post("/crafts/{craft_id}/reports", response_model=ReportOut, status_code=201)
def report_craft(
    craft_id: int,
    body: ReportIn,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> ReportOut:
    """Report a published post.

    `reason` is a short label and `details` is what is wrong. Both are
    required. One person can have one open report on a post. A second
    report is 409 until an admin dismisses the first or hides the post.
    Drafts and hidden posts cannot be reported. An admin reads the queue
    at GET /api/admin/reports.
    """
    craft = visible_craft(db, craft_id, user)
    if craft.status != "published":
        raise HTTPException(status_code=400, detail="Only published posts can be reported.")
    already = (
        db.query(Report.id)
        .filter(Report.reporter_id == user.id, Report.craft_id == craft.id)
        .first()
    )
    if already is not None:
        raise HTTPException(
            status_code=409,
            detail="You already reported this post. It is waiting for an admin.",
        )
    report = Report(
        craft_id=craft.id,
        reporter_id=user.id,
        reason=body.reason,
        details=body.details,
    )
    db.add(report)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="You already reported this post. It is waiting for an admin.",
        ) from None
    db.refresh(report)
    return ReportOut(
        id=report.id,
        craft_id=report.craft_id,
        reason=report.reason,
        details=report.details,
        created_at=report.created_at,
    )


@router.get("/reports", response_model=list[ReportOut])
def my_reports(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> list[ReportOut]:
    """Reports the current user has sent that are still open.

    Dismissing or hiding deletes the row, so it leaves this list. The
    admin queue is GET /api/admin/reports, and anyone else gets 403 there.
    """
    rows = (
        db.query(Report)
        .filter(Report.reporter_id == user.id)
        .order_by(Report.created_at.desc())
        .all()
    )
    return [
        ReportOut(
            id=row.id,
            craft_id=row.craft_id,
            reason=row.reason,
            details=row.details,
            created_at=row.created_at,
        )
        for row in rows
    ]

