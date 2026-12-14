
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


# CREATE COMMENT
class CommentCreate(BaseModel):

    content: str = Field(
        min_length=1,
        max_length=5000,
    )


# UPDATE COMMENT
class CommentUpdate(BaseModel):

    content: str = Field(
        min_length=1,
        max_length=5000,
    )


# COMMENT RESPONSE
class CommentResponse(BaseModel):

    id: UUID
    content: str
    task_id: UUID
    author_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
    )
