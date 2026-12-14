
from datetime import datetime
from uuid import UUID
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


TaskStatus = Literal[
    "todo",
    "in_progress",
    "completed",
]

TaskPriority = Literal[
    "low",
    "medium",
    "high",
    "urgent",
]


# CREATE TASK
class TaskCreate(BaseModel):

    title: str = Field(
        min_length=2,
        max_length=200,
    )

    description: str | None = Field(
        default=None,
        max_length=5000,
    )

    priority: TaskPriority = "medium"

    assignee_id: UUID | None = None

    due_date: datetime | None = None


# UPDATE TASK
class TaskUpdate(BaseModel):

    title: str | None = Field(
        default=None,
        min_length=2,
        max_length=200,
    )

    description: str | None = Field(
        default=None,
        max_length=5000,
    )

    priority: TaskPriority | None = None
    status: TaskStatus | None = None

    assignee_id: UUID | None = None
    due_date: datetime | None = None

    # Reject explicit null for non-nullable fields.
    # Omitted fields remain valid.
    from pydantic import model_validator

    @model_validator(mode="after")
    def validate_non_nullable_fields(self):
        if "priority" in self.model_fields_set and self.priority is None:
            raise ValueError("Priority cannot be null")

        if "status" in self.model_fields_set and self.status is None:
            raise ValueError("Status cannot be null")

        return self


# CHANGE TASK STATUS
class TaskStatusUpdate(BaseModel):

    status: TaskStatus


# CHANGE ASSIGNEE
class TaskAssigneeUpdate(BaseModel):
    assignee_id: UUID | None


# TASK RESPONSE
class TaskResponse(BaseModel):

    id: UUID
    title: str
    description: str | None

    status: str
    priority: str

    project_id: UUID
    assignee_id: UUID | None
    created_by_id: UUID

    due_date: datetime | None

    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
    )


# PAGINATION RESPONSE
class TaskListResponse(BaseModel):

    items: list[TaskResponse]

    total: int
    page: int
    size: int
    pages: int
