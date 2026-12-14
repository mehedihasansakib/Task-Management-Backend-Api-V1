
from math import ceil
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.task import Task
from app.services.activity_service import record_activity
from app.schemas.task import TaskCreate, TaskUpdate
from app.services.notification_service import create_notification


# ==========================================
# GET PROJECT AND CHECK ACCESS
# ==========================================

async def get_task_project(
    db: AsyncSession,
    project_id: UUID,
    user: User,
):
    project = await db.get(Project, project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )

    if project.owner_id == user.id:
        return project, "owner"

    membership = await db.get(
        ProjectMember,
        (project_id, user.id),
    )

    if membership is None:
        raise HTTPException(
            status_code=403,
            detail="You do not have access to this project",
        )

    return project, membership.role


# ==========================================
# CHECK TASK EDIT PERMISSION
# ==========================================

async def require_task_editor(
    db: AsyncSession,
    project_id: UUID,
    user: User,
):
    project, role = await get_task_project(
        db,
        project_id,
        user,
    )

    if role not in ("owner", "admin", "member"):
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to modify tasks",
        )

    return project, role


# ==========================================
# VALIDATE ASSIGNEE
# ==========================================

async def validate_assignee(
    db: AsyncSession,
    project: Project,
    assignee_id: UUID | None,
):

    if assignee_id is None:
        return

    if assignee_id == project.owner_id:
        owner = await db.get(User, assignee_id)

        if owner is None or not owner.is_active:
            raise HTTPException(
                status_code=400,
                detail="Project owner is not active",
            )

        return

    member = await db.get(User, assignee_id)

    if member is None or not member.is_active:
        raise HTTPException(
            status_code=404,
            detail="Active assignee not found",
        )

    membership = await db.get(
        ProjectMember,
        (project.id, assignee_id),
    )

    if membership is None:
        raise HTTPException(
            status_code=400,
            detail="Assignee must belong to this project",
        )


# ==========================================
# CREATE TASK
# ==========================================

async def create_task(
    db: AsyncSession,
    project_id: UUID,
    user: User,
    data: TaskCreate,
):

    project, role = await require_task_editor(
        db,
        project_id,
        user,
    )

    await validate_assignee(
        db,
        project,
        data.assignee_id,
    )

    task = Task(
        title=data.title.strip(),
        description=data.description,
        priority=data.priority,
        status="todo",
        project_id=project.id,
        assignee_id=data.assignee_id,
        created_by_id=user.id,
        due_date=data.due_date,
    )

    db.add(task)
    
    await db.flush()

    await record_activity(
        db=db,
        task_id=task.id,
        actor_id=user.id,
        action="task_created",
        details={
            "title": task.title,
        },
    )
    
    if task.assignee_id and task.assignee_id != user.id:

        await create_notification(
            db=db,
            recipient_id=task.assignee_id,
            actor_id=user.id,
            notification_type="task_assigned",
            title="New task assigned",
            message=(
                f'{user.full_name} assigned you to '
                f'"{task.title}".'
            ),
            project_id=task.project_id,
            task_id=task.id,
        )

    await db.commit()
    await db.refresh(task)

    return task


# ==========================================
# LIST PROJECT TASKS
# ==========================================

async def list_tasks(
    db: AsyncSession,
    project_id: UUID,
    user: User,
    page: int = 1,
    size: int = 10,
    search: str | None = None,
    status: str | None = None,
    priority: str | None = None,
    assignee_id: UUID | None = None,
):

    await get_task_project(
        db,
        project_id,
        user,
    )

    query = select(Task).where(
        Task.project_id == project_id
    )

    if search:
        term = f"%{search.strip()}%"

        query = query.where(
            or_(
                Task.title.ilike(term),
                Task.description.ilike(term),
            )
        )

    if status:
        query = query.where(
            Task.status == status
        )

    if priority:
        query = query.where(
            Task.priority == priority
        )

    if assignee_id:
        query = query.where(
            Task.assignee_id == assignee_id
        )

    count_query = select(
        func.count()
    ).select_from(
        query.order_by(None).subquery()
    )

    total = await db.scalar(count_query) or 0

    result = await db.execute(
        query
        .order_by(Task.created_at.desc(), Task.id)
        .offset((page - 1) * size)
        .limit(size)
    )

    tasks = result.scalars().all()

    return {
        "items": tasks,
        "total": total,
        "page": page,
        "size": size,
        "pages": ceil(total / size) if total else 0,
    }


# ==========================================
# GET SINGLE TASK
# ==========================================

async def get_task(
    db: AsyncSession,
    project_id: UUID,
    task_id: UUID,
    user: User,
):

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

    return task


# ==========================================
# UPDATE TASK
# ==========================================

async def update_task(
    db: AsyncSession,
    project_id: UUID,
    task_id: UUID,
    user: User,
    data: TaskUpdate,
):

    project, role = await require_task_editor(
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

    update_data = data.model_dump(
        exclude_unset=True
    )

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No update fields provided",
        )

    if "title" in update_data:
        title = update_data["title"]

        if title is None or not title.strip():
            raise HTTPException(
                status_code=422,
                detail="Task title cannot be empty",
            )

        update_data["title"] = title.strip()

    if "assignee_id" in update_data:
        await validate_assignee(
            db,
            project,
            update_data["assignee_id"],
        )
        
    old_status = task.status

    # Your existing task update logic goes here.

    if task.status != old_status:

        recipients = {
            task.created_by_id,
            task.assignee_id,
        }

        recipients.discard(None)
        recipients.discard(user.id)

        for recipient_id in recipients:

            await create_notification(
                db=db,
                recipient_id=recipient_id,
                actor_id=user.id,
                notification_type="task_status_changed",
                title="Task status changed",
                message=(
                    f'{user.full_name} changed '
                    f'"{task.title}" status to '
                    f'{task.status}.'
                ),
                project_id=task.project_id,
                task_id=task.id,
            )

    changes = {}

    for field, new_value in update_data.items():

        old_value = getattr(task, field)

        if field in ("assignee_id",):
            old_value = str(old_value) if old_value else None
            new_value = str(new_value) if new_value else None

        if old_value != new_value:

            changes[field] = {
                "old": old_value,
                "new": new_value,
            }

            setattr(
                task,
                field,
                new_value if field == "assignee_id" else new_value,
            )

    if changes:

        await record_activity(
            db=db,
            task_id=task.id,
            actor_id=user.id,
            action="task_updated",
            details=changes,
        )

    await db.commit()
    await db.refresh(task)

    return task


# ==========================================
# UPDATE TASK STATUS
# ==========================================

async def update_task_status(
    db: AsyncSession,
    project_id: UUID,
    task_id: UUID,
    user: User,
    status: str,
):

    return await update_task(
        db,
        project_id,
        task_id,
        user,
        TaskUpdate(status=status),
    )


# ==========================================
# UPDATE TASK ASSIGNEE
# ==========================================

async def update_task_assignee(
    db: AsyncSession,
    project_id: UUID,
    task_id: UUID,
    user: User,
    assignee_id: UUID | None,
):

    return await update_task(
        db,
        project_id,
        task_id,
        user,
        TaskUpdate(assignee_id=assignee_id),
    )


# ==========================================
# DELETE TASK
# ==========================================

async def delete_task(
    db: AsyncSession,
    project_id: UUID,
    task_id: UUID,
    user: User,
):

    project, role = await get_task_project(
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

    # Owner, admin, or original creator can delete.
    if not (
        role in ("owner", "admin")
        or task.created_by_id == user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="You cannot delete this task",
        )

    await db.delete(task)
    await db.commit()

    return {
        "message": "Task deleted successfully"
    }
