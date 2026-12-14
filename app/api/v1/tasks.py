
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.user import User
from app.api.deps import get_current_user

from app.schemas.task import (
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskListResponse,
    TaskStatusUpdate,
    TaskAssigneeUpdate,
)

from app.services.task_service import (
    create_task,
    list_tasks,
    get_task,
    update_task,
    update_task_status,
    update_task_assignee,
    delete_task,
)


router = APIRouter(
    prefix="/projects/{project_id}/tasks",
    tags=["Task Management"],
)


# ==========================================
# CREATE TASK
# ==========================================

@router.post(
    "",
    response_model=TaskResponse,
    status_code=201,
)
async def create(
    project_id: UUID,
    data: TaskCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await create_task(
        db,
        project_id,
        current_user,
        data,
    )


# ==========================================
# LIST PROJECT TASKS
# ==========================================

@router.get(
    "",
    response_model=TaskListResponse,
)
async def list_project_tasks(
    project_id: UUID,
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    search: str | None = Query(None, max_length=100),
    status: str | None = Query(
        None,
        pattern="^(todo|in_progress|completed)$",
    ),
    priority: str | None = Query(
        None,
        pattern="^(low|medium|high|urgent)$",
    ),
    assignee_id: UUID | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await list_tasks(
        db,
        project_id,
        current_user,
        page,
        size,
        search,
        status,
        priority,
        assignee_id,
    )


# ==========================================
# GET TASK DETAILS
# ==========================================

@router.get(
    "/{task_id}",
    response_model=TaskResponse,
)
async def details(
    project_id: UUID,
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await get_task(
        db,
        project_id,
        task_id,
        current_user,
    )


# ==========================================
# UPDATE TASK
# ==========================================

@router.patch(
    "/{task_id}",
    response_model=TaskResponse,
)
async def update(
    project_id: UUID,
    task_id: UUID,
    data: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await update_task(
        db,
        project_id,
        task_id,
        current_user,
        data,
    )


# ==========================================
# UPDATE TASK STATUS
# ==========================================

@router.patch(
    "/{task_id}/status",
    response_model=TaskResponse,
)
async def change_status(
    project_id: UUID,
    task_id: UUID,
    data: TaskStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await update_task_status(
        db,
        project_id,
        task_id,
        current_user,
        data.status,
    )


# ==========================================
# UPDATE TASK ASSIGNEE
# ==========================================

@router.patch(
    "/{task_id}/assignee",
    response_model=TaskResponse,
)
async def change_assignee(
    project_id: UUID,
    task_id: UUID,
    data: TaskAssigneeUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await update_task_assignee(
        db,
        project_id,
        task_id,
        current_user,
        data.assignee_id,
    )


# ==========================================
# DELETE TASK
# ==========================================

@router.delete("/{task_id}")
async def delete(
    project_id: UUID,
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await delete_task(
        db,
        project_id,
        task_id,
        current_user,
    )
