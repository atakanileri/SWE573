"""Stories and comments on a published post.

A story is one person's own experience with this craft, or a similar
one. A comment is an ordinary note. They are two tables and two lists.
Neither one is the author's backstory (that field stays on the craft),
and neither one has replies. Newest first, same as the feed.

Both tables are new, so startup's create_all creates them on a database
that already has crafts. See docs/adr/010-stories-comments.md.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session as DbSession
from sqlalchemy.orm import joinedload

from app.auth import get_current_user, is_admin
from app.database import get_db
from app.models import Craft, CraftComment, CraftStory, User
from app.routers.crafts import visible_craft
from app.schemas import CommentIn, ContributionOut, StoryIn

router = APIRouter(prefix="/api", tags=["stories and comments"])

# The feed stops at 200. These lists do the same, so one post cannot
# return an unbounded page.
LIST_LIMIT = 200


def _published_craft(db: DbSession, craft_id: int, user: User) -> Craft:
    """The post these lists hang off.

    Drafts and hidden posts are not a place for stories or comments.
    A draft the caller cannot see is already a 404 from visible_craft,
    the same answer as a missing post.
    """
    craft = visible_craft(db, craft_id, user)
    if craft.status != "published":
        raise HTTPException(
            status_code=400,
            detail="Stories and comments are only on a published post.",
        )
    return craft


def _out(row: CraftStory | CraftComment, user: User) -> ContributionOut:
    return ContributionOut(
        id=row.id,
        craft_id=row.craft_id,
        body=row.body,
        author_name=row.author.display_name,
        mine=row.author_id == user.id,
        created_at=row.created_at,
    )


def _list(db: DbSession, model, craft: Craft, user: User) -> list[ContributionOut]:
    rows = (
        db.query(model)
        .options(joinedload(model.author))
        .filter(model.craft_id == craft.id)
        .order_by(model.created_at.desc(), model.id.desc())
        .limit(LIST_LIMIT)
        .all()
    )
    return [_out(row, user) for row in rows]


def _add(db: DbSession, model, craft: Craft, user: User, body: str) -> ContributionOut:
    row = model(craft_id=craft.id, author_id=user.id, body=body)
    db.add(row)
    db.commit()
    db.refresh(row)
    return _out(row, user)


def _delete(db: DbSession, model, craft: Craft, entry_id: int, user: User, noun: str) -> None:
    row = db.get(model, entry_id)
    if row is None or row.craft_id != craft.id:
        raise HTTPException(status_code=404, detail=f"That {noun} was not found.")
    if row.author_id != user.id and not is_admin(db, user):
        raise HTTPException(
            status_code=403,
            detail=f"You can only delete your own {noun}.",
        )
    db.delete(row)
    db.commit()


@router.get("/crafts/{craft_id}/stories", response_model=list[ContributionOut])
def list_stories(
    craft_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> list[ContributionOut]:
    """Stories on one published post, newest first.

    A story is the writer's own experience. It is not the backstory
    stored on the craft, and this list has no replies.
    """
    craft = _published_craft(db, craft_id, user)
    return _list(db, CraftStory, craft, user)


@router.post("/crafts/{craft_id}/stories", response_model=ContributionOut, status_code=201)
def add_story(
    craft_id: int,
    payload: StoryIn,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> ContributionOut:
    """Add a story on a published post.

    Any logged-in user can do this, including the author of the post.
    Empty text is rejected. The craft's backstory field is not changed.
    """
    craft = _published_craft(db, craft_id, user)
    return _add(db, CraftStory, craft, user, payload.body)


@router.delete("/crafts/{craft_id}/stories/{story_id}", status_code=204)
def delete_story(
    craft_id: int,
    story_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> Response:
    """Delete a story.

    The person who wrote it can delete it. An admin can delete any.
    Someone else's story is 403.
    """
    craft = _published_craft(db, craft_id, user)
    _delete(db, CraftStory, craft, story_id, user, "story")
    return Response(status_code=204)


@router.get("/crafts/{craft_id}/comments", response_model=list[ContributionOut])
def list_comments(
    craft_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> list[ContributionOut]:
    """Comments on one published post, newest first.

    A separate list from stories. No replies under a comment.
    """
    craft = _published_craft(db, craft_id, user)
    return _list(db, CraftComment, craft, user)


@router.post("/crafts/{craft_id}/comments", response_model=ContributionOut, status_code=201)
def add_comment(
    craft_id: int,
    payload: CommentIn,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> ContributionOut:
    """Add a comment on a published post.

    Any logged-in user can do this, including the author of the post.
    Empty text is rejected.
    """
    craft = _published_craft(db, craft_id, user)
    return _add(db, CraftComment, craft, user, payload.body)


@router.delete("/crafts/{craft_id}/comments/{comment_id}", status_code=204)
def delete_comment(
    craft_id: int,
    comment_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[DbSession, Depends(get_db)],
) -> Response:
    """Delete a comment.

    The person who wrote it can delete it. An admin can delete any.
    Someone else's comment is 403.
    """
    craft = _published_craft(db, craft_id, user)
    _delete(db, CraftComment, craft, comment_id, user, "comment")
    return Response(status_code=204)
