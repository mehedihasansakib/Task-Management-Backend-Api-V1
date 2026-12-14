import uuid

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID

    actor_id: uuid.UUID | None

    project_id: uuid.UUID | None

    task_id: uuid.UUID | None

    notification_type: str

    title: str

    message: str

    is_read: bool

    details: dict | None

    created_at: datetime

    read_at: datetime | None


class NotificationListResponse(BaseModel):

    items: list[NotificationResponse]

    total: int

    page: int

    size: int

    pages: int


class UnreadCountResponse(BaseModel):

    unread_count: int