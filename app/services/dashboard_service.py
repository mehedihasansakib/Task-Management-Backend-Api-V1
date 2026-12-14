
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException

from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.task import Task
from app.models.user import User

from app.services.task_service import get_task_project

# ==========================================
# PROJECTS ACCESSIBLE TO CURRENT USER
# ==========================================

def accessible_projects_query(user: User):

    membership_exists = (
        select(ProjectMember.project_id)
        .where(
            ProjectMember.project_id == Project.id,
            ProjectMember.user_id == user.id,
        )
        .exists()
    )

    return select(Project.id).where(
        or_(
            Project.owner_id == user.id,
            membership_exists,
        )
    )

# ==========================================
# TASK STATISTICS HELPER
# ==========================================

async def get_task_statistics(
    db: AsyncSession,
    task_query,
):

    now = datetime.now(timezone.utc)

    total = await db.scalar(
        select(func.count()).select_from(
            task_query.subquery()
        )
    ) or 0

    todo = await db.scalar(
        select(func.count(Task.id)).where(
            Task.id.in_(task_query),
            Task.status == "todo",
        )
    ) or 0

    in_progress = await db.scalar(
        select(func.count(Task.id)).where(
            Task.id.in_(task_query),
            Task.status == "in_progress",
        )
    ) or 0

    completed = await db.scalar(
        select(func.count(Task.id)).where(
            Task.id.in_(task_query),
            Task.status == "completed",
        )
    ) or 0

    overdue = await db.scalar(
        select(func.count(Task.id)).where(
            Task.id.in_(task_query),
            Task.due_date < now,
            Task.status != "completed",
        )
    ) or 0

    return {
        "total": total,
        "todo": todo,
        "in_progress": in_progress,
        "completed": completed,
        "overdue": overdue,
    }

# ==========================================
# DISTRIBUTION HELPER
# ==========================================

async def get_distribution(
    db: AsyncSession,
    task_query,
    column,
):

    result = await db.execute(
        select(
            column,
            func.count(Task.id),
        )
        .where(Task.id.in_(task_query))
        .group_by(column)
        .order_by(column)
    )

    return [
        {
            "name": name,
            "count": count,
        }
        for name, count in result.all()
    ]

# ==========================================
# OVERALL DASHBOARD
# ==========================================

async def get_dashboard_overview(
    db: AsyncSession,
    user: User,
):

    project_query = accessible_projects_query(user)

    total_projects = await db.scalar(
        select(func.count(Project.id)).where(
            Project.id.in_(project_query)
        )
    ) or 0

    task_query = select(Task.id).where(
        Task.project_id.in_(project_query)
    )

    statistics = await get_task_statistics(
        db,
        task_query,
    )

    status_distribution = await get_distribution(
        db,
        task_query,
        Task.status,
    )

    priority_distribution = await get_distribution(
        db,
        task_query,
        Task.priority,
    )

    return {
        "total_projects": total_projects,
        "task_statistics": statistics,
        "status_distribution": status_distribution,
        "priority_distribution": priority_distribution,
    }

# ==========================================
# PROJECT DASHBOARD
# ==========================================

async def get_project_dashboard(
    db: AsyncSession,
    project_id: UUID,
    user: User,
):

    project, role = await get_task_project(
        db,
        project_id,
        user,
    )

    task_query = select(Task.id).where(
        Task.project_id == project_id
    )

    statistics = await get_task_statistics(
        db,
        task_query,
    )

    status_distribution = await get_distribution(
        db,
        task_query,
        Task.status,
    )

    priority_distribution = await get_distribution(
        db,
        task_query,
        Task.priority,
    )

    total = statistics["total"]
    completed = statistics["completed"]

    progress = (
        round((completed / total) * 100, 2)
        if total else 0.0
    )

    return {
        "project_id": project.id,
        "project_name": project.name,
        "total_tasks": total,
        "completed_tasks": completed,
        "pending_tasks": total - completed,
        "overdue_tasks": statistics["overdue"],
        "progress_percentage": progress,
        "status_distribution": status_distribution,
        "priority_distribution": priority_distribution,
    }

# ==========================================
# MY ASSIGNED TASKS DASHBOARD
# ==========================================

async def get_my_tasks_dashboard(
    db: AsyncSession,
    user: User,
):

    project_query = accessible_projects_query(user)

    task_query = select(Task.id).where(
        Task.assignee_id == user.id,
        Task.project_id.in_(project_query),
    )

    statistics = await get_task_statistics(
        db,
        task_query,
    )

    return {
        "total_assigned": statistics["total"],
        "todo": statistics["todo"],
        "in_progress": statistics["in_progress"],
        "completed": statistics["completed"],
        "overdue": statistics["overdue"],
    }