
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import HTTPException

from app.models.task import Task
from app.models.task_activity import TaskActivity
from app.models.user import User



# ==========================================
# RECORD ACTIVITY
# ==========================================

async def record_activity(
    db: AsyncSession,
    task_id: UUID,
    actor_id: UUID,
    action: str,
    details: dict | None = None,
):

    activity = TaskActivity(
        task_id=task_id,
        actor_id=actor_id,
        action=action,
        details=details or {},
    )

    db.add(activity)

    return activity

# ==========================================
# LIST TASK ACTIVITY
# ==========================================

async def list_task_activity(
    db: AsyncSession,
    project_id: UUID,
    task_id: UUID,
    user: User,
):
    from app.services.task_service import get_task_project
    await get_task_project(
        db,
        project_id,
        user,
    )

    task = await db.scalar(
        select(Task).where(
            Task.id == task_id,
            Task.project_id == project_id,
        )
    )

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    result = await db.execute(
        select(TaskActivity)
        .where(TaskActivity.task_id == task_id)
        .order_by(TaskActivity.created_at.desc())
    )

    return result.scalars().all()