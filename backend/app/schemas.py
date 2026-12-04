"""Request and response shapes.

These are what show up in the /docs page. The database models stay separate
so a response can't accidentally include a password hash or an email address
on a craft post.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator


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
    title: str = Field(min_length=1, max_length=140)
    description: str = Field(default="", max_length=4000)
    image_url: str = Field(default="", max_length=500)
    category: str = Field(default="", max_length=80)
    tags: list[str] = Field(default_factory=list)
    dimensions: str = Field(default="", max_length=120)
    colors: str = Field(default="", max_length=200)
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
    status: Literal["published", "draft"] = "published"

    @field_validator(
        "title",
        "description",
        "category",
        "dimensions",
        "colors",
        "tools",
        "backstory",
        "note",
        "location_text",
    )
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()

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
    dimensions: str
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
    # circle has to have a center. See docs/adr/010-map.md.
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
