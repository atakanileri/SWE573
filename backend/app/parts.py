"""Extra pieces of one craft.

A part is one row in craft_parts: a name, a material, a color, and a
short detail. The crafts table is not changed. create_all creates this
table. A craft with no rows here is still one piece and publishes the
same way as before. See docs/adr/015-multipart-crafts.md.
"""

from sqlalchemy.orm import Session as DbSession

from app.models import Craft, CraftPart
from app.schemas import CraftPartIn, CraftPartOut


def part_outs(craft: Craft) -> list[CraftPartOut]:
    """The parts in the order the poster saved them."""
    rows = sorted(list(craft.parts or []), key=lambda row: (row.position, row.id or 0))
    return [
        CraftPartOut(
            name=row.name,
            material=row.material or "",
            color=row.color or "",
            details=row.details or "",
        )
        for row in rows
    ]


def replace_parts(db: DbSession, craft: Craft, parts: list[CraftPartIn]) -> None:
    """Replace every part of this craft with the list the form just sent.

    The form sends the whole list, including when it is empty. An empty
    list means the craft has no extra parts. craft.id has to exist, so
    a brand-new craft is flushed before this runs.
    """
    db.query(CraftPart).filter(CraftPart.craft_id == craft.id).delete()
    for index, part in enumerate(parts):
        db.add(
            CraftPart(
                craft_id=craft.id,
                position=index,
                name=part.name,
                material=part.material,
                color=part.color,
                details=part.details,
            )
        )
    db.flush()
    # Drop a cached list so the response reads the rows just written.
    db.expire(craft, ["parts"])


def delete_parts(db: DbSession, craft_id: int) -> None:
    """Remove the part rows before the craft row.

    Each part points at the craft. The database will not delete the
    craft while those rows are still there.
    """
    db.query(CraftPart).filter(CraftPart.craft_id == craft_id).delete()
