
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.user import User
from app.api.deps import get_current_user

from app.schemas.activity import ActivityResponse

from app.services.activity_service import (
    list_task_activity,
)

router = APIRouter(
    prefix="/projects/{project_id}/tasks/{task_id}/activities",
    tags=["Task Activity"],
)

@router.get(
    "",
    response_model=list[ActivityResponse],
)
async def list_activities(
    project_id: UUID,
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await list_task_activity(
        db,
        project_id,
        task_id,
        current_user,
    )