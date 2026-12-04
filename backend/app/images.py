"""Rules for craft photos.

The routes in routers/images.py call these. The bytes live in the
craft_images table. This file does not write to disk.
"""

from fastapi import HTTPException, UploadFile

from app.models import Craft, CraftImage
from app.schemas import CraftImageOut

# 2 MiB. "About 2 MB" in the requirement. Seven of these is 14 MB, which
# is the reason a bytea column is acceptable on the free database.
MAX_PHOTOS = 7
MAX_PHOTO_BYTES = 2 * 1024 * 1024
_READ_BLOCK = 64 * 1024


def photo_type(data: bytes) -> str | None:
    """Content type from the file signature, or None.

    The filename and the browser's Content-Type are not trusted. A text
    file renamed to photo.jpg does not start with one of these.
    """
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def read_upload(upload: UploadFile) -> bytes:
    """Read one upload, stopping once it is past the size limit.

    Reading the whole request first would hold a much larger file in
    memory just to reject it.
    """
    chunks: list[bytes] = []
    total = 0
    while True:
        block = upload.file.read(_READ_BLOCK)
        if not block:
            break
        total += len(block)
        if total > MAX_PHOTO_BYTES:
            raise HTTPException(status_code=422, detail="Each photo must be 2 MB or smaller.")
        chunks.append(block)
    data = b"".join(chunks)
    if not data:
        raise HTTPException(status_code=422, detail="That file is empty.")
    if photo_type(data) is None:
        raise HTTPException(status_code=422, detail="Photos must be jpeg, png, or webp.")
    return data


def ordered_images(craft: Craft) -> list[CraftImage]:
    return sorted(list(craft.images or []), key=lambda row: (row.position, row.id))


def image_outs(craft: Craft) -> list[CraftImageOut]:
    """Cover first. The bytes are not included."""
    return [
        CraftImageOut(
            id=row.id,
            position=row.position,
            content_type=row.content_type,
            url=f"/api/crafts/{craft.id}/images/{row.id}",
        )
        for row in ordered_images(craft)
    ]
