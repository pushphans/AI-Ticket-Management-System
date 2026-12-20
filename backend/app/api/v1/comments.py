import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.core.exceptions import NotFound
from app.db.session import get_db
from app.models import Comment, User
from app.schemas.comment import CommentRead, CommentUpdate
from app.services import comment as comment_service

router = APIRouter(prefix="/comments", tags=["comments"])


@router.patch("/{comment_id}", response_model=CommentRead)
async def edit_comment(
    comment_id: uuid.UUID,
    body: CommentUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    comment = await db.get(Comment, comment_id)
    if comment is None:
        raise NotFound("Comment not found")
    comment = await comment_service.edit_comment(db, user, comment, body.body)
    return CommentRead.model_validate(comment)


@router.delete("/{comment_id}", status_code=204)
async def delete_comment(
    comment_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    comment = await db.get(Comment, comment_id)
    if comment is None:
        raise NotFound("Comment not found")
    await comment_service.delete_comment(db, user, comment)
