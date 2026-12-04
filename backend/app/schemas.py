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
    # Filled in on register, so the stubbed email check is visible in /docs.
    note: str | None = None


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
    colors: str = Field(default="", max_length=200)
    tools: str = Field(default="", max_length=300)
    backstory: str = Field(default="", max_length=4000)
    note: str = Field(default="", max_length=4000)
    location_text: str = Field(default="", max_length=200)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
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

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for tag in value:
            tag = tag.strip().lower().lstrip("#")
            if tag and tag not in cleaned:
                cleaned.append(tag)
        return cleaned


class CraftOut(BaseModel):
    id: int
    title: str
    description: str
    image_url: str
    category: str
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
    latitude: float | None
    longitude: float | None
    status: str
    card_height: int
    author_name: str
    # True when the logged-in user wrote this post. The UI uses it for Edit.
    owner: bool
    favorited: bool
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
