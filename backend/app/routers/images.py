"""Upload, reorder, remove, and serve craft photos.

One file per request. The page sends multipart here because api() in
app.js only sends JSON. The bytes go in craft_images, not onto disk.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from sqlalchemy.orm import Session as DbSession

from app.auth import get_current_user
from app.database import get_db
from app.images import MAX_PHOTOS, image_outs, photo_type, read_upload
from app.models import Craft, CraftImage, User
from app.routers.crafts import can_see, visible_craft
from app.schemas import CraftImageOut, ImageOrderIn

router = APIRouter(prefix="/api", tags=["photos"])


def _author_craft(db: DbSession, craft_id: int, user: User) -> Craft:
    """The same gate as editing a post: your own, and not a hidden one."""
    craft = db.get(Craft, craft_id)
    if craft is None or not can_see(db, craft, user):
        raise HTTPException(status_code=404, detail="Craft not found.")
    if craft.status == "hidden":
        raise HTTPException(
            status_code=400,
            detail="A hidden post stays hidden until an admin restores it.",
        )
    if craft.author_id != user.id:
        raise HTTPException(status_code=403, detail="You can only change your own posts.")
    return craft


def _photos(db: DbSession, craft_id: int) -> list[CraftImage]:
    return (
        db.query(CraftImage)
        .filter(CraftImage.craft_id == craft_id)
        .order_by(CraftImage.position, CraftImage.id)
        .all()
    )


def _renumber(rows: list[CraftImage]) -> None:
    for index, row in enumerate(rows):
        row.position = index


@router.post("/crafts/{craft_id}/images", response_model=CraftImageOut, status_code=201)
def upload_image(
    craft_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
    file: UploadFile = File(description="One jpeg, png, or webp, up to 2 MB."),
) -> CraftImageOut:
    """Add one photo. The new photo goes at the end. The first is the cover.

    At most 7 photos. The type is taken from the file signature, not from
    the filename. A draft may have none. Publishing checks the count.
    """
    craft = _author_craft(db, craft_id, user)
    rows = _photos(db, craft.id)
    if len(rows) >= MAX_PHOTOS:
        raise HTTPException(status_code=422, detail="A craft can have at most 7 photos.")
    data = read_upload(file)
    content_type = photo_type(data)
    if content_type is None:
        raise HTTPException(status_code=422, detail="Photos must be jpeg, png, or webp.")
    image = CraftImage(
        craft_id=craft.id,
        position=len(rows),
        content_type=content_type,
        data=data,
    )
    db.add(image)
    db.commit()
    db.refresh(image)
    return CraftImageOut(
        id=image.id,
        position=image.position,
        content_type=image.content_type,
        url=f"/api/crafts/{craft.id}/images/{image.id}",
    )


@router.get(
    "/crafts/{craft_id}/images/{image_id}",
    responses={
        200: {
            "content": {"image/jpeg": {}, "image/png": {}, "image/webp": {}},
            "description": "The photo bytes.",
        }
    },
)
def get_image(
    craft_id: int,
    image_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> Response:
    """Serve one photo.

    An img tag cannot set Authorization, so the page fetches this with
    the bearer token and shows a blob URL. The same login rules as the
    post apply: a draft photo is 404 for anyone but the author.
    """
    craft = visible_craft(db, craft_id, user)
    image = db.get(CraftImage, image_id)
    if image is None or image.craft_id != craft.id:
        raise HTTPException(status_code=404, detail="Photo not found.")
    return Response(
        content=bytes(image.data),
        media_type=image.content_type,
        headers={"Cache-Control": "private"},
    )


@router.delete("/crafts/{craft_id}/images/{image_id}", status_code=204)
def delete_image(
    craft_id: int,
    image_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> Response:
    """Remove one photo.

    A published post has to keep at least one. Save it as a draft first
    if the last photo should go. The remaining photos are renumbered so
    position 0 is still the cover.
    """
    craft = _author_craft(db, craft_id, user)
    image = db.get(CraftImage, image_id)
    if image is None or image.craft_id != craft.id:
        raise HTTPException(status_code=404, detail="Photo not found.")
    rows = _photos(db, craft.id)
    if craft.status == "published" and len(rows) <= 1:
        raise HTTPException(
            status_code=422,
            detail=(
                "A published post needs at least one photo. "
                "Save it as a draft if you want to remove the last one."
            ),
        )
    db.delete(image)
    # autoflush is off, so the query below would still see this row.
    db.flush()
    _renumber(_photos(db, craft.id))
    db.commit()
    return Response(status_code=204)


@router.put("/crafts/{craft_id}/images/order", response_model=list[CraftImageOut])
def reorder_images(
    craft_id: int,
    body: ImageOrderIn,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> list[CraftImageOut]:
    """Set the order. The first id becomes the cover.

    The list has to be exactly the photos this craft already has.
    """
    craft = _author_craft(db, craft_id, user)
    rows = _photos(db, craft.id)
    if len(body.ids) != len(set(body.ids)) or sorted(body.ids) != sorted(row.id for row in rows):
        raise HTTPException(
            status_code=422,
            detail="Send every photo id for this craft, once, in the new order.",
        )
    by_id = {row.id: row for row in rows}
    for index, image_id in enumerate(body.ids):
        by_id[image_id].position = index
    db.commit()
    db.refresh(craft)
    return image_outs(craft)
