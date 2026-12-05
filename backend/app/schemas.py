"""Request and response shapes.

These are what show up in the /docs page. The database models stay separate
so a response can't accidentally include a password hash or an email address
on a craft post.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.craft_details import UNITS, youtube_video_id


class HealthOut(BaseModel):
    status: str


class CounterOut(BaseModel):
    count: int


class VisitIn(BaseModel):
    """A page name for one visit. The route only keeps a short known name."""

    path: str = Field(default="page", max_length=40)


class CountWindow(BaseModel):
    """How many rows exist in all, in the last 7 days, and in the last 30."""

    total: int
    last_7_days: int
    last_30_days: int


class DayCount(BaseModel):
    """One UTC calendar day on the traffic graph.

    A day with no rows is still included, and its counts are zero, so the
    line has a point for every day.
    """

    date: str
    visits: int
    new_users: int
    new_posts: int


class AnalyticsOut(BaseModel):
    """Traffic numbers for the admin page.

    `new_posts` counts crafts whose status is published. Drafts and hidden
    posts are left out. Visits are rows in `visits`, not the demo counter.
    `days` is the last 30 UTC dates, oldest first, including quiet days.
    """

    visits: CountWindow
    new_users: CountWindow
    new_posts: CountWindow
    days: list[DayCount]


class UserOut(BaseModel):
    id: int
    email: str
    display_name: str
    # The page uses this to show Approve and Reject. It is not a secret:
    # the demo account is the admin, and a registered account is not.
    is_admin: bool = False


class TokenOut(BaseModel):
    token: str
    user: UserOut
    # Login leaves this empty. The field stays so an older client that
    # reads `note` still gets a value.
    note: str | None = None


class RegisterOut(BaseModel):
    """Register does not log the person in. They open the email link first."""

    email: str
    message: str


class ResendIn(BaseModel):
    email: EmailStr


class MessageOut(BaseModel):
    message: str


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    display_name: str = Field(min_length=1, max_length=80)

    @field_validator("display_name")
    @classmethod
    def name_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Display name is required.")
        return cleaned


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class CraftPartIn(BaseModel):
    """One piece of a craft that has more than one part.

    The name is required. Material, color, and the short detail can be
    empty. A craft with no extra parts sends [] or leaves `parts` out.
    """

    name: str = Field(min_length=1, max_length=80)
    material: str = Field(default="", max_length=80)
    color: str = Field(default="", max_length=80)
    details: str = Field(default="", max_length=400)

    @field_validator("name", "material", "color", "details", mode="before")
    @classmethod
    def strip_part(cls, value: object) -> object:
        if value is None:
            return ""
        if isinstance(value, str):
            return value.strip()
        return value


class CraftPartOut(BaseModel):
    """One part, in the order the poster saved it. No email, no ids."""

    name: str
    material: str
    color: str
    details: str


class CraftIn(BaseModel):
    """A craft post.

    To publish, send height and width, or a diameter, and a unit
    (cm, mm, m, or inch). Depth is optional. pattern and youtube_url
    are optional. A draft only needs a title.
    """

    title: str = Field(min_length=1, max_length=140)
    description: str = Field(default="", max_length=4000)
    image_url: str = Field(default="", max_length=500)
    category: str = Field(default="", max_length=80)
    # Optional. Keys come from GET /api/category-fields. A value is one of
    # the options, or a short answer when the person picked Other. Empty
    # does not block publishing. See docs/adr/016-category-fields.md.
    category_fields: dict[str, str] = Field(
        default_factory=dict,
        description=(
            "Optional answers for this category. Keys are the names from "
            "GET /api/category-fields. A value is one of the options, or "
            "at most 80 characters when the person picked Other. "
            "Leaving this empty does not block publishing."
        ),
    )
    tags: list[str] = Field(default_factory=list)
    height: float | None = Field(
        default=None,
        gt=0,
        le=1_000_000,
        description="Height in the chosen unit. With width, this is enough to publish.",
    )
    width: float | None = Field(
        default=None,
        gt=0,
        le=1_000_000,
        description="Width in the chosen unit. With height, this is enough to publish.",
    )
    depth: float | None = Field(
        default=None,
        gt=0,
        le=1_000_000,
        description="Depth in the chosen unit. Leave empty for a flat piece such as a kilim.",
    )
    diameter: float | None = Field(
        default=None,
        gt=0,
        le=1_000_000,
        description="Diameter of a round piece. On its own this is enough to publish.",
    )
    unit: Literal["", "cm", "mm", "m", "inch"] = Field(
        default="",
        description="cm, mm, m, or inch. Required when the post is published.",
    )
    pattern: str = Field(
        default="",
        max_length=500,
        description="Optional pattern, for example a green kilim with yellow and blue crosses.",
    )
    youtube_url: str = Field(
        default="",
        max_length=500,
        description="Optional youtube.com or youtu.be link about making or using the craft.",
    )
    colors: str = Field(
        default="",
        max_length=200,
        description=(
            "Color names, separated by commas. A color from the picker is a "
            "readable name and a hex, for example clay #c2755a. Plain words "
            "are still valid."
        ),
    )
    tools: str = Field(default="", max_length=300)
    backstory: str = Field(default="", max_length=4000)
    note: str = Field(default="", max_length=4000)
    location_text: str = Field(default="", max_length=200)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    # pin: the point above is exact. area: that point is the center of a
    # circle. Empty means the older request, with no row in craft_locations.
    # A post that already has coordinates is still shown as a pin.
    location_mode: Literal["pin", "area"] | None = Field(
        default=None,
        description=(
            "pin stores an exact point. area stores a circle around that point. "
            "Leave this empty to keep coordinates the way older posts did."
        ),
    )
    radius_km: float | None = Field(
        default=None,
        ge=1,
        le=50,
        description="Kilometers for an area, from 1 to 50. Leave empty for a pin.",
    )
    parts: list[CraftPartIn] = Field(
        default_factory=list,
        max_length=12,
        description=(
            "Optional pieces of this craft. Each has a name, a material, a color, "
            "and a short detail. Send [] when the craft is one piece. "
            "A save replaces the whole list."
        ),
    )
    status: Literal["published", "draft"] = "published"

    @field_validator("unit", mode="before")
    @classmethod
    def clean_unit(cls, value: object) -> object:
        if value is None:
            return ""
        if not isinstance(value, str):
            raise ValueError("Pick a unit (cm, mm, m, or inch).")
        cleaned = value.strip().lower()
        if cleaned and cleaned not in UNITS:
            raise ValueError("Pick a unit (cm, mm, m, or inch).")
        return cleaned

    @field_validator("pattern", "youtube_url", mode="before")
    @classmethod
    def empty_text_if_null(cls, value: object) -> object:
        if value is None:
            return ""
        return value

    @field_validator(
        "title",
        "description",
        "category",
        "pattern",
        "colors",
        "tools",
        "backstory",
        "note",
        "location_text",
    )
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("youtube_url")
    @classmethod
    def youtube_link(cls, value: str) -> str:
        value = value.strip()
        if not value:
            return ""
        if youtube_video_id(value) is None:
            raise ValueError("Use a youtube.com or youtu.be video link.")
        return value

    @field_validator("image_url")
    @classmethod
    def image_url_http(cls, value: str) -> str:
        value = value.strip()
        if value and not (value.startswith("http://") or value.startswith("https://")):
            raise ValueError("Image URL should start with http:// or https://.")
        return value

    @field_validator("category_fields", mode="before")
    @classmethod
    def clean_category_fields(cls, value: object) -> dict[str, str]:
        """Drop blanks and a bare Other. The real check is in check_rules."""
        if value is None:
            return {}
        if not isinstance(value, dict):
            raise ValueError("Category fields should be an object of names and answers.")
        cleaned: dict[str, str] = {}
        for key, raw in value.items():
            if not isinstance(key, str) or not isinstance(raw, str):
                raise ValueError("Each category field is a short text answer.")
            name = key.strip()
            text = raw.strip()
            # "Other" on its own means the text box was left empty.
            if name and text and text != "Other":
                cleaned[name] = text
        return cleaned

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for tag in value:
            tag = tag.strip().lower().lstrip("#")
            if tag and tag not in cleaned:
                cleaned.append(tag)
        return cleaned


class CategoryFieldSpec(BaseModel):
    """One dropdown for a category. The last option is Other."""

    key: str
    label: str
    options: list[str]


class CategoryFieldOut(BaseModel):
    """One filled answer, with the label the post page shows."""

    key: str
    label: str
    value: str


class CraftImageOut(BaseModel):
    """One uploaded photo, without the bytes.

    `url` is the path that serves the file. The list on a craft is in
    display order, and the first item is the cover. `image_url` is a
    separate field: an old link, used only when this list is empty.
    """

    id: int
    position: int
    content_type: str
    url: str


class ImageOrderIn(BaseModel):
    """Every photo id of one craft, cover first."""

    ids: list[int]


class CraftOut(BaseModel):
    id: int
    title: str
    description: str
    image_url: str
    images: list[CraftImageOut] = Field(default_factory=list)
    category: str
    # Filled optional answers for this category. Empty when none were set.
    category_fields: list[CategoryFieldOut] = Field(default_factory=list)
    tags: list[str]
    # Short size line. New posts fill this from the numbers ("120 × 180 cm").
    # Older posts still have whatever text was saved before craft_details.
    dimensions: str
    height: float | None = None
    width: float | None = None
    depth: float | None = None
    diameter: float | None = None
    unit: str = ""
    pattern: str = ""
    youtube_url: str = ""
    # Set only when youtube_url is a video link. The page embeds this id.
    youtube_id: str = ""
    colors: str
    tools: str
    backstory: str
    note: str
    location_text: str
    # Exact point. Null when this person should not see a pin. That is
    # everyone except the author, and only when location_mode is "area".
    latitude: float | None = Field(
        description="Exact pin. Null for other people when the author chose an area."
    )
    longitude: float | None = Field(
        description="Exact pin. Null for other people when the author chose an area."
    )
    location_mode: Literal["pin", "area"] | None = Field(
        description=(
            "pin, area, or null when the post has no point. "
            "Posts saved before the map, if they have coordinates, come back as pin."
        )
    )
    radius_km: float | None = Field(
        description="Circle radius in kilometers. Null unless location_mode is area."
    )
    # Center of the circle. The page draws the disk from these and does not
    # drop a marker on them. Empty for a pin. For an area they are the same
    # stored center the author set, including for other people, because a
    # circle has to have a center. See docs/adr/014-map.md.
    circle_latitude: float | None = Field(
        description="Center of the area circle. Null for a pin."
    )
    circle_longitude: float | None = Field(
        description="Center of the area circle. Null for a pin."
    )
    status: str
    card_height: int
    author_name: str
    # True when the logged-in user wrote this post. The UI uses it for Edit.
    owner: bool
    favorited: bool
    # Empty when the craft is one piece. Order is the order the poster saved.
    parts: list[CraftPartOut] = Field(default_factory=list)
    created_at: datetime


class FavoriteOut(BaseModel):
    favorited: bool


class ReportIn(BaseModel):
    reason: str = Field(min_length=3, max_length=200)
    details: str = Field(min_length=3, max_length=2000)

    @field_validator("reason", "details")
    @classmethod
    def strip_report(cls, value: str) -> str:
        return value.strip()


class ReportOut(BaseModel):
    id: int
    craft_id: int
    reason: str
    details: str
    created_at: datetime


class AdminReportOut(BaseModel):
    """One open report, for the admin queue.

    The reporter's email is not included. The display name is enough to
    see who sent it, same as a proposal.
    """

    id: int
    craft_id: int
    craft_title: str
    craft_status: str
    reporter_name: str
    reason: str
    details: str
    created_at: datetime


class ModeratedCraftOut(BaseModel):
    """A post an admin just hid, restored, or is looking at in the hidden list."""

    id: int
    title: str
    status: str
    author_name: str


class StoryIn(BaseModel):
    """A visitor's own experience. Not the author's backstory field."""

    body: str = Field(
        min_length=1,
        max_length=2000,
        examples=["I wove a smaller kilim with the same madder red."],
    )

    @field_validator("body")
    @classmethod
    def story_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Write something first.")
        return cleaned


class CommentIn(BaseModel):
    """An ordinary comment. Shorter than a story, and a separate list."""

    body: str = Field(
        min_length=1,
        max_length=1000,
        examples=["The colors in this one are very clear."],
    )

    @field_validator("body")
    @classmethod
    def comment_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Write something first.")
        return cleaned


class ContributionOut(BaseModel):
    """One story or one comment.

    The two lists use the same fields. They are still separate routes
    and separate tables, so a story never shows up as a comment.
    """

    id: int
    craft_id: int
    body: str
    author_name: str
    # True when the logged-in user wrote this. The page uses it for Delete.
    mine: bool
    created_at: datetime


class ProposalIn(BaseModel):
    kind: Literal["category", "tag"]
    name: str = Field(min_length=1, max_length=80)


class ProposalOut(BaseModel):
    id: int
    kind: str
    name: str
    status: str
    # Display name of the person who proposed it. Empty for the starter list.
    # The email is not included.
    proposed_by: str | None = None
    mine: bool
    created_at: datetime
