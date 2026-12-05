"""Tables for the prototype.

One row in `counter` is the little proof-the-API-works number.
It is not site traffic. A page view is a row in `visits`.
Craft posts, users, sessions, favorites and reports are the rest.
Categories and tags live in `vocabulary`. Who is an admin lives in
`admins`, not as a column on the user. See docs/adr/008-tag-approval.md.
"""

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, LargeBinary, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.database import Base


def utcnow() -> datetime:
    # Stored as UTC. SQLite doesn't have a real timestamp type, so this is
    # just a Python datetime written into a text column.
    from datetime import timezone

    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(80))
    password_hash: Mapped[str] = mapped_column(String(255))
    # This column was already on `users` when the site was deployed.
    # create_all will not add a column, and it will not change this one.
    # Login does not read it. The check is a row in email_verifications.
    # See docs/adr/017-email-verification.md.
    email_verified: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    crafts: Mapped[list["Craft"]] = relationship(back_populates="author")


class EmailVerification(Base):
    """One email check for one user.

    A new table, so create_all adds it on the database that is already
    deployed. A new column on users would not be added. No row means the
    account was created before this check (the sample users, the admin, or
    anyone who registered earlier) and that person can still log in. A row
    with verified_at empty is waiting for the link. The email contains the
    random token. This table stores only the SHA-256 of that token.
    See docs/adr/017-email-verification.md.
    """

    __tablename__ = "email_verifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), default="", index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # The resend route refuses a second email until a minute after this.
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    user: Mapped[User] = relationship()


class Craft(Base):
    __tablename__ = "crafts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(140))
    description: Mapped[str] = mapped_column(Text, default="")
    image_url: Mapped[str] = mapped_column(String(500), default="")
    category: Mapped[str] = mapped_column(String(80), default="")
    tags: Mapped[list] = mapped_column(JSON, default=list)
    # Free-text size from before the structured fields. New posts still
    # write a short line here ("120 × 180 cm") so search keeps working.
    # The numbers themselves are on craft_details. See
    # docs/adr/013-craft-details.md.
    dimensions: Mapped[str] = mapped_column(String(120), default="")
    colors: Mapped[str] = mapped_column(String(200), default="")
    tools: Mapped[str] = mapped_column(String(300), default="")
    backstory: Mapped[str] = mapped_column(Text, default="")
    note: Mapped[str] = mapped_column(Text, default="")
    location_text: Mapped[str] = mapped_column(String(200), default="")
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    # "published" shows up in the feed. "draft" is the same row before it is
    # published, and only the author can see it. "hidden" is a published post
    # an admin took out of the feed after a report. No extra column: status
    # was already there. See docs/adr/009-reports.md.
    status: Mapped[str] = mapped_column(String(20), default="published", index=True)
    # How tall the grey placeholder is, in pixels. Seeded posts use the
    # heights from the mockup so the masonry grid looks similar. New posts
    # just get a default.
    card_height: Mapped[int] = mapped_column(Integer, default=240)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    author: Mapped[User] = relationship(back_populates="crafts")
    # The delete routes remove this row themselves, the same way they
    # remove favorites and reports. The foreign key also cascades when
    # the database is enforcing foreign keys.
    detail: Mapped["CraftDetail | None"] = relationship(
        back_populates="craft",
        uselist=False,
    )
    images: Mapped[list["CraftImage"]] = relationship(back_populates="craft")
    # Extra pieces of this craft. None of these rows means one piece.
    # See docs/adr/015-multipart-crafts.md.
    parts: Mapped[list["CraftPart"]] = relationship(back_populates="craft")
    # Pin or area for the map. Missing on posts saved before that table
    # existed; those still have latitude and longitude on this row.
    # See docs/adr/014-map.md.
    location_detail: Mapped["CraftLocation | None"] = relationship(
        back_populates="craft", uselist=False
    )
    # Optional answers that depend on the category. A new table, so they
    # are not columns on crafts. See docs/adr/016-category-fields.md.
    category_fields: Mapped[list["CraftCategoryField"]] = relationship(
        back_populates="craft"
    )


class CraftDetail(Base):
    """Size, pattern, and an optional video for one craft.

    One row per craft. A new table, so create_all adds it on the database
    that is already deployed. A new column on crafts would not be added.
    Posts saved before this table have no row. Their size is still the
    old dimensions text. See docs/adr/013-craft-details.md.
    """

    __tablename__ = "craft_details"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    craft_id: Mapped[int] = mapped_column(
        ForeignKey("crafts.id", ondelete="CASCADE"),
        unique=True,
        index=True,
    )
    height: Mapped[float | None] = mapped_column(Float, nullable=True)
    width: Mapped[float | None] = mapped_column(Float, nullable=True)
    # Empty for a flat piece such as a kilim or a rug.
    depth: Mapped[float | None] = mapped_column(Float, nullable=True)
    # Set for a round piece. It can stand in for height and width.
    diameter: Mapped[float | None] = mapped_column(Float, nullable=True)
    # "", or one of cm, mm, m, inch.
    unit: Mapped[str] = mapped_column(String(16), default="")
    pattern: Mapped[str] = mapped_column(Text, default="")
    youtube_url: Mapped[str] = mapped_column(String(500), default="")

    craft: Mapped[Craft] = relationship(back_populates="detail")


class CraftCategoryField(Base):
    """One optional answer for the category of one craft.

    A new table, so create_all adds it on the database that is already
    deployed. A new column on crafts, or on craft_details, would not be
    added. The craft's category says which list the key belongs to.
    Empty answers are not stored. See docs/adr/016-category-fields.md.
    """

    __tablename__ = "craft_category_fields"
    __table_args__ = (
        UniqueConstraint("craft_id", "field_key", name="uq_craft_category_field"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    craft_id: Mapped[int] = mapped_column(
        ForeignKey("crafts.id", ondelete="CASCADE"),
        index=True,
    )
    # A key from the catalog, such as "fiber" or "clay_type".
    field_key: Mapped[str] = mapped_column(String(40))
    # The chosen option, or the short text the person typed for Other.
    value: Mapped[str] = mapped_column(String(80))

    craft: Mapped[Craft] = relationship(back_populates="category_fields")


class CraftImage(Base):
    """One uploaded photo.

    The bytes are in this table (BYTEA on Postgres, a BLOB on SQLite), not
    on the web server's disk. Render wipes that disk on redeploy, and
    create_all will create a new table but will not add a column to
    `crafts`, which is already there. position 0 is the cover. The old
    `crafts.image_url` column stays for posts that only have a link.
    See docs/adr/011-craft-images.md.
    """

    __tablename__ = "craft_images"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    craft_id: Mapped[int] = mapped_column(ForeignKey("crafts.id"), index=True)
    position: Mapped[int] = mapped_column(Integer, default=0)
    content_type: Mapped[str] = mapped_column(String(40))
    data: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    craft: Mapped[Craft] = relationship(back_populates="images")


class CraftPart(Base):
    """One piece of a craft that is made of more than one part.

    A new table, so create_all adds it on the database that is already
    running. A column on crafts would not be added. A craft with no rows
    here is a single piece and publishes the same way as before.
    position 0 is the first part the poster typed. See
    docs/adr/015-multipart-crafts.md.
    """

    __tablename__ = "craft_parts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    craft_id: Mapped[int] = mapped_column(ForeignKey("crafts.id"), index=True)
    position: Mapped[int] = mapped_column(Integer, default=0)
    name: Mapped[str] = mapped_column(String(80))
    material: Mapped[str] = mapped_column(String(80), default="")
    color: Mapped[str] = mapped_column(String(80), default="")
    details: Mapped[str] = mapped_column(String(400), default="")

    craft: Mapped[Craft] = relationship(back_populates="parts")


class CraftLocation(Base):
    """How the map draws this craft. One row per craft, or none.

    `crafts` already exists on the deployed database. create_all will not
    add a column to it, so the pin-or-area choice is this table instead.
    The center stays in crafts.latitude and crafts.longitude, which were
    already columns. mode is "pin" or "area". radius_km is only set for
    an area, and it is kilometers. See docs/adr/014-map.md.
    """

    __tablename__ = "craft_locations"

    craft_id: Mapped[int] = mapped_column(ForeignKey("crafts.id"), primary_key=True)
    mode: Mapped[str] = mapped_column(String(10))
    radius_km: Mapped[float | None] = mapped_column(Float, nullable=True)

    craft: Mapped[Craft] = relationship(back_populates="location_detail")


class Favorite(Base):
    __tablename__ = "favorites"
    __table_args__ = (UniqueConstraint("user_id", "craft_id", name="uq_favorite"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    craft_id: Mapped[int] = mapped_column(ForeignKey("crafts.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Report(Base):
    """One open report on a published post.

    There is no status column. This table has been in the database since
    the prototype, and create_all does not add a column to a table that
    already exists. An open report is a row. Dismiss or hide deletes the
    row. Hiding the post reuses crafts.status ("hidden"). See
    docs/adr/009-reports.md.

    One person, one open report per post. The route checks that. The
    unique constraint is only created when the table is new, so the route
    check is the one that also works on the deployed database.
    """

    __tablename__ = "reports"
    __table_args__ = (UniqueConstraint("reporter_id", "craft_id", name="uq_open_report"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    craft_id: Mapped[int] = mapped_column(ForeignKey("crafts.id"), index=True)
    reporter_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    reason: Mapped[str] = mapped_column(String(200))
    details: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    reporter: Mapped[User] = relationship()
    craft: Mapped[Craft] = relationship()


class CraftStory(Base):
    """One person's experience with this craft, or a similar one.

    This is not the author's backstory. That text stays on
    crafts.backstory and is required to publish. There is no parent id,
    so the list is flat: a story is not a reply to another story.
    A new table, so create_all adds it on the database that is already
    running. A column on crafts would not be added.
    """

    __tablename__ = "craft_stories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    craft_id: Mapped[int] = mapped_column(ForeignKey("crafts.id"), index=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    author: Mapped[User] = relationship()
    craft: Mapped[Craft] = relationship()


class CraftComment(Base):
    """An ordinary comment on a published post.

    A different table from craft_stories so the two lists cannot get
    mixed. No parent id, so comments are flat too. Not a reply to a
    story, and not the backstory.
    """

    __tablename__ = "craft_comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    craft_id: Mapped[int] = mapped_column(ForeignKey("crafts.id"), index=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    author: Mapped[User] = relationship()
    craft: Mapped[Craft] = relationship()


class Vocabulary(Base):
    """One category or tag.

    status is "official" (it can be picked on a post), "pending" (someone
    proposed it), or "rejected". The craft still stores the name as text.
    name_key is the lowercase form, so "Pottery" and "pottery" cannot both
    exist. A new table is created by create_all; a new column on crafts
    would not be.
    """

    __tablename__ = "vocabulary"
    __table_args__ = (UniqueConstraint("kind", "name_key", name="uq_vocabulary_kind_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # "category" or "tag".
    kind: Mapped[str] = mapped_column(String(20), index=True)
    name: Mapped[str] = mapped_column(String(80))
    name_key: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    # Empty for the starter list copied from constants.py.
    proposed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    proposer: Mapped[User | None] = relationship()


class Admin(Base):
    """A user who can approve tag and category proposals.

    This is a table of its own so create_all can add it on the Render
    database. A role column on users would not be added to a table that
    already has rows.
    """

    __tablename__ = "admins"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user: Mapped[User] = relationship()


class Counter(Base):
    """Single-row table. id is always 1.

    This is the old demo button that proves a request hit the database.
    It is not site traffic. Visits live in `visits`.
    """

    __tablename__ = "counter"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    value: Mapped[int] = mapped_column(Integer, default=0)


class Visit(Base):
    """One page view.

    A new table, so create_all adds it on the database that is already
    running. The row is a short page name and a time. There is no IP
    address and no user id. The counter table is not used for this.
    """

    __tablename__ = "visits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # One of a few names such as "browse" or "landing". Not a full URL,
    # so a search query is not stored.
    path: Mapped[str] = mapped_column(String(40), default="page")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
