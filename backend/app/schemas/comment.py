import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.user import UserBrief


class CommentCreate(BaseModel):
    body: str = Field(min_length=1, max_length=5_000)
    is_internal: bool = False


class CommentUpdate(BaseModel):
    body: str = Field(min_length=1, max_length=5_000)


class CommentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    ticket_id: uuid.UUID
    author: UserBrief
    body: str
    is_internal: bool
    created_at: datetime
    updated_at: datetime
