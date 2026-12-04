"""Structured size, pattern text, and a YouTube link.

These live in the craft_details table, not as new columns on crafts.
create_all creates a missing table. It does not add a column to a table
that already has rows. See docs/adr/013-craft-details.md.

Publishing needs a unit and either both height and width, or a diameter.
Depth is optional, so a flat piece such as a kilim can leave it empty.
"""

import re
from urllib.parse import parse_qs, urlparse

# The form dropdown and the API use these four. "in" is not an alias.
UNITS = ("cm", "mm", "m", "inch")

# A normal YouTube video id is 11 characters. The page embeds this id,
# never the raw link the person typed.
_VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
_YOUTUBE_HOSTS = ("youtube.com", "m.youtube.com")
_PATH_WITH_ID = ("embed", "shorts", "v", "live")


def publish_dimension_errors(
    height: float | None,
    width: float | None,
    diameter: float | None,
    unit: str,
) -> list[str]:
    """What is still missing before a post can be published.

    Depth is not checked. Empty depth is a flat piece, not an error.
    A draft does not call this.
    """
    errors: list[str] = []
    has_height_and_width = height is not None and width is not None
    if not has_height_and_width and diameter is None:
        errors.append(
            "Dimensions are required to publish: add height and width, or a diameter. "
            "Depth can be left empty."
        )
    if not unit:
        errors.append("Pick a unit (cm, mm, m, or inch) for the dimensions.")
    return errors


def format_number(value: float) -> str:
    """120.0 is shown as 120. 12.5 stays 12.5."""
    text = f"{value:.6f}".rstrip("0").rstrip(".")
    if text in ("", "-0"):
        return "0"
    return text


def format_dimensions(
    height: float | None,
    width: float | None,
    depth: float | None,
    diameter: float | None,
    unit: str,
) -> str:
    """Short line stored on the old crafts.dimensions column.

    New posts still write that column so search, and a page that only
    knows the old field, keep working. Examples: "120 × 180 cm",
    "120 × 180 × 2 cm", "Ø 30 cm".
    """
    unit = (unit or "").strip()
    parts: list[str] = []
    sides = [value for value in (height, width, depth) if value is not None]
    if sides:
        line = " × ".join(format_number(value) for value in sides)
        parts.append(f"{line} {unit}" if unit else line)
    if diameter is not None:
        line = "Ø " + format_number(diameter)
        parts.append(f"{line} {unit}" if unit else line)
    return ", ".join(parts)


def youtube_video_id(url: str) -> str | None:
    """Return the video id, or None if this is not a YouTube video link.

    Accepted hosts are youtube.com, m.youtube.com, and youtu.be.
    Accepted paths are /watch?v=, /embed/, /shorts/, /v/, /live/, and
    a youtu.be short link. Anything else is rejected, including another
    video site and a YouTube page that is not one video.
    """
    raw = url.strip()
    if not raw or any(char.isspace() for char in raw):
        return None
    try:
        parsed = urlparse(raw)
    except ValueError:
        return None
    if parsed.scheme not in ("http", "https") or parsed.username or parsed.password:
        return None
    host = (parsed.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    parts = [part for part in parsed.path.split("/") if part]
    video_id = ""
    if host == "youtu.be":
        video_id = parts[0] if parts else ""
    elif host in _YOUTUBE_HOSTS:
        if not parts or parts[0] == "watch":
            video_id = parse_qs(parsed.query).get("v", [""])[0]
        elif len(parts) >= 2 and parts[0] in _PATH_WITH_ID:
            video_id = parts[1]
        else:
            return None
    else:
        return None
    video_id = video_id.strip()
    if not _VIDEO_ID.fullmatch(video_id):
        return None
    return video_id
