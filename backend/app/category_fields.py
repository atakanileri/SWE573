"""Optional fields that depend on the craft's category.

These rows live in craft_category_fields, not as new columns on crafts
or on craft_details. create_all creates a missing table. It does not add
a column to a table that already exists. See docs/adr/016-category-fields.md.

Each dropdown ends with Other. The page shows a short text box for Other.
The stored value is the chosen option, or that short text. The word
"Other" itself is not stored. Empty answers are not stored. None of
these answers are required to publish.
"""

from sqlalchemy.orm import Session as DbSession

from app.models import Craft, CraftCategoryField

# A free-text answer, used when the person picks Other.
MAX_VALUE = 80


def _field(key: str, label: str, options: list[str]) -> dict:
    """One dropdown. Other is always last, so the page can reveal a text box."""
    return {"key": key, "label": label, "options": options + ["Other"]}


# Metalwork is listed here even though it is not in the starter categories.
# The form shows these fields only when the person picks that category.
# An admin can add the name "Metalwork" and then it can be picked.
CATALOG: dict[str, list[dict]] = {
    "Textiles": [
        _field("technique", "Technique", ["Kilim weaving", "Carpet weaving", "Knitting", "Crochet", "Felting"]),
        _field("fiber", "Fiber", ["Wool", "Cotton", "Silk", "Linen", "Goat hair"]),
        _field("motif_name", "Motif name", ["Eli belinde", "Ram's horn", "Tree of life", "Eye", "Star"]),
    ],
    "Pottery": [
        _field("form", "Form", ["Bowl", "Plate", "Jug", "Cup", "Vase"]),
        _field("finish", "Finish", ["Glazed", "Unglazed", "Burnished", "Slipped", "Painted"]),
        _field("clay_type", "Clay type", ["Earthenware", "Stoneware", "Terracotta", "Porcelain"]),
    ],
    "Carving": [
        _field("material", "Material", ["Wood", "Stone", "Bone", "Horn"]),
        _field("technique", "Technique", ["Chip carving", "Relief", "Whittling", "Incising"]),
        _field("object_type", "Object type", ["Spoon", "Box", "Figure", "Panel"]),
    ],
    "Jewelry": [
        _field("piece_type", "Piece type", ["Necklace", "Bracelet", "Earring", "Ring", "Brooch"]),
        _field("main_material", "Main material", ["Silver", "Gold", "Copper", "Beads", "Glass"]),
        _field("stone", "Stone/gem", ["None", "Turquoise", "Coral", "Agate", "Amber"]),
    ],
    "Painting": [
        _field("support", "Support", ["Paper", "Canvas", "Wood", "Wall", "Leather"]),
        _field("medium", "Medium", ["Watercolor", "Oil", "Gouache", "Ink", "Pigment"]),
        _field("subject", "Subject", ["Pattern", "Portrait", "Landscape", "Still life", "Scene"]),
    ],
    "Embroidery": [
        _field("stitch_type", "Stitch type", ["Cross stitch", "Satin stitch", "Chain stitch", "Couching"]),
        _field("base_fabric", "Base fabric", ["Cotton", "Linen", "Silk", "Wool"]),
        _field("thread", "Thread", ["Cotton", "Silk", "Wool", "Metallic"]),
    ],
    "Metalwork": [
        _field("metal", "Metal", ["Copper", "Silver", "Brass", "Iron", "Tin"]),
        _field("technique", "Technique", ["Hammering", "Casting", "Engraving", "Repoussé"]),
        _field("object_type", "Object type", ["Tray", "Bowl", "Lamp", "Tool", "Ornament"]),
    ],
}


def catalog_public() -> dict[str, list[dict]]:
    """The lists the form asks for. Options include Other at the end."""
    return {
        name: [
            {"key": field["key"], "label": field["label"], "options": list(field["options"])}
            for field in fields
        ]
        for name, fields in CATALOG.items()
    }


def category_field_errors(category: str, fields: dict[str, str]) -> list[str]:
    """Sentences for check_rules. An empty list means the answers are fine.

    A category that is not in the catalog (for example Baskets) accepts
    no extra answers. Leaving the object empty is always fine, including
    on a published post.
    """
    spec = CATALOG.get(category)
    if spec is None:
        if fields:
            name = category or "This category"
            return [f"{name} has no extra fields."]
        return []
    labels = {field["key"]: field["label"] for field in spec}
    errors: list[str] = []
    for key, value in fields.items():
        if key not in labels:
            errors.append(f"'{key}' is not a field for {category}.")
            continue
        if len(value) > MAX_VALUE:
            errors.append(f"{labels[key]} can be at most {MAX_VALUE} characters.")
    return errors


def save_category_fields(db: DbSession, craft: Craft, category: str, fields: dict[str, str]) -> None:
    """Replace this craft's answers with the ones for the current category.

    Call this after the craft has an id. A key that does not belong to
    the category is dropped. Switching category removes the old answers,
    because those keys are no longer in the wanted set. Updating a value
    in place avoids a unique-key clash with the row that is still there.
    """
    spec = CATALOG.get(category) or []
    allowed = {field["key"] for field in spec}
    wanted = {key: value for key, value in fields.items() if key in allowed and value}
    existing = (
        db.query(CraftCategoryField).filter(CraftCategoryField.craft_id == craft.id).all()
    )
    by_key = {row.field_key: row for row in existing}
    for key, value in wanted.items():
        row = by_key.pop(key, None)
        if row is None:
            db.add(CraftCategoryField(craft_id=craft.id, field_key=key, value=value))
        elif row.value != value:
            row.value = value
    for row in by_key.values():
        db.delete(row)


def delete_category_fields(db: DbSession, craft_id: int) -> None:
    """Drop the answers before the craft row.

    The rows point at the craft. The database will not delete the craft
    while they are still there. Favorites and photos are removed the same way.
    """
    db.query(CraftCategoryField).filter(CraftCategoryField.craft_id == craft_id).delete()


def fields_out(craft: Craft) -> list[dict[str, str]]:
    """Filled answers, in the same order as the form.

    A category with no catalog, or a post with no answers, is an empty list.
    """
    spec = CATALOG.get(craft.category or "")
    if not spec:
        return []
    by_key = {row.field_key: row.value for row in craft.category_fields}
    found: list[dict[str, str]] = []
    for field in spec:
        value = (by_key.get(field["key"]) or "").strip()
        if not value:
            continue
        found.append({"key": field["key"], "label": field["label"], "value": value})
    return found
