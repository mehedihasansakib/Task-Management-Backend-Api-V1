
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ActivityResponse(BaseModel):

    id: UUID
    task_id: UUID
    actor_id: UUID
    action: str
    details: dict
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
    )