
from datetime import datetime
from uuid import UUID

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
)


# CREATE PROJECT
class ProjectCreate(BaseModel):

    name: str = Field(
        min_length=2,
        max_length=150,
    )

    description: str | None = Field(
        default=None,
        max_length=5000,
    )


# UPDATE PROJECT
class ProjectUpdate(BaseModel):

    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )

    description: str | None = Field(
        default=None,
        max_length=5000,
    )


# PROJECT RESPONSE
class ProjectResponse(BaseModel):

    id: UUID
    name: str
    description: str | None
    owner_id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
    )


# ADD MEMBER
class ProjectMemberCreate(BaseModel):

    user_id: UUID

    role: str = Field(
        default="member",
        pattern="^(admin|member|viewer)$",
    )


# UPDATE MEMBER ROLE
class ProjectMemberUpdate(BaseModel):

    role: str = Field(
        pattern="^(admin|member|viewer)$",
    )


# MEMBER RESPONSE
class ProjectMemberResponse(BaseModel):

    project_id: UUID
    user_id: UUID
    role: str
    joined_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
    )


# PROJECT LIST RESPONSE
class ProjectListResponse(BaseModel):

    items: list[ProjectResponse]
    total: int
    page: int
    size: int
    pages: int
