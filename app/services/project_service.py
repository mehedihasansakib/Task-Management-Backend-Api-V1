
from math import ceil
from uuid import UUID

from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import HTTPException

from app.models.user import User
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.task import Task

from app.schemas.project import (
    ProjectCreate,
    ProjectUpdate,
)

from app.services.notification_service import create_notification


# ==========================================
# CHECK PROJECT ACCESS
# ==========================================

async def get_project_role(
    db: AsyncSession,
    project: Project,
    user: User,
):

    # Owner has full project permissions
    if project.owner_id == user.id:
        return "owner"

    result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == user.id,
        )
    )

    membership = result.scalar_one_or_none()

    if membership is None:
        raise HTTPException(
            status_code=403,
            detail="You are not a member of this project",
        )

    return membership.role


# ==========================================
# GET PROJECT AND CHECK ACCESS
# ==========================================

async def get_accessible_project(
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

    await get_project_role(db, project, user)

    return project


# ==========================================
# REQUIRE PROJECT ADMIN
# ==========================================

async def require_project_admin(
    db: AsyncSession,
    project: Project,
    user: User,
):

    role = await get_project_role(
        db,
        project,
        user,
    )

    if role not in ("owner", "admin"):
        raise HTTPException(
            status_code=403,
            detail="Project administrator permission required",
        )

    return role


# ==========================================
# CREATE PROJECT
# ==========================================

async def create_project(
    db: AsyncSession,
    user: User,
    data: ProjectCreate,
):

    project = Project(
        name=data.name.strip(),
        description=data.description,
        owner_id=user.id,
    )

    db.add(project)

    await db.commit()
    await db.refresh(project)

    return project


# ==========================================
# LIST MY PROJECTS
# ==========================================

async def list_projects(
    db: AsyncSession,
    user: User,
    page: int = 1,
    size: int = 10,
    search: str | None = None,
):

    query = (
        select(Project)
        .outerjoin(
            ProjectMember,
            ProjectMember.project_id == Project.id,
        )
        .where(
            or_(
                Project.owner_id == user.id,
                ProjectMember.user_id == user.id,
            )
        )
    )

    if search:
        search_term = f"%{search.strip()}%"

        query = query.where(
            or_(
                Project.name.ilike(search_term),
                Project.description.ilike(search_term),
            )
        )

    count_query = select(func.count()).select_from(
        query.order_by(None).subquery()
    )

    total = await db.scalar(count_query) or 0

    result = await db.execute(
        query
        .distinct()
        .order_by(Project.created_at.desc(), Project.id)
        .offset((page - 1) * size)
        .limit(size)
    )

    projects = result.scalars().all()

    return {
        "items": projects,
        "total": total,
        "page": page,
        "size": size,
        "pages": ceil(total / size) if total else 0,
    }


# ==========================================
# GET PROJECT DETAILS
# ==========================================

async def get_project(
    db: AsyncSession,
    project_id: UUID,
    user: User,
):

    return await get_accessible_project(
        db,
        project_id,
        user,
    )


# ==========================================
# UPDATE PROJECT
# ==========================================

async def update_project(
    db: AsyncSession,
    project_id: UUID,
    user: User,
    data: ProjectUpdate,
):

    project = await get_accessible_project(
        db,
        project_id,
        user,
    )

    await require_project_admin(
        db,
        project,
        user,
    )

    update_data = data.model_dump(
        exclude_unset=True
    )

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No update fields provided",
        )

    for field, value in update_data.items():

        if value is None and field == "name":
            raise HTTPException(
                status_code=422,
                detail="Project name cannot be null",
            )

        if isinstance(value, str) and field == "name":
            value = value.strip()

            if not value:
                raise HTTPException(
                    status_code=422,
                    detail="Project name cannot be empty",
                )

        setattr(project, field, value)

    await db.commit()
    await db.refresh(project)

    return project


# ==========================================
# DELETE PROJECT
# ==========================================

async def delete_project(
    db: AsyncSession,
    project_id: UUID,
    user: User,
):

    project = await get_accessible_project(
        db,
        project_id,
        user,
    )

    if project.owner_id != user.id:
        raise HTTPException(
            status_code=403,
            detail="Only the project owner can delete it",
        )

    # Preserve task history and authorship.
    # This initial implementation allows deletion
    # only when the project has no tasks.

    task_count = await db.scalar(
        select(func.count())
        .select_from(Task)
        .where(Task.project_id == project.id)
    )

    if task_count:
        raise HTTPException(
            status_code=409,
            detail="Cannot delete a project containing tasks",
        )

    await db.delete(project)
    await db.commit()

    return {
        "message": "Project deleted successfully"
    }


# ==========================================
# ADD PROJECT MEMBER
# ==========================================

async def add_project_member(
    db: AsyncSession,
    project_id: UUID,
    current_user: User,
    user_id: UUID,
    role: str,
):

    project = await get_accessible_project(
        db,
        project_id,
        current_user,
    )

    await require_project_admin(
        db,
        project,
        current_user,
    )

    if user_id == project.owner_id:
        raise HTTPException(
            status_code=400,
            detail="Project owner already has full access",
        )

    member = await db.get(User, user_id)

    if member is None or not member.is_active:
        raise HTTPException(
            status_code=404,
            detail="Active user not found",
        )

    existing = await db.get(
        ProjectMember,
        (project_id, user_id),
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="User is already a project member",
        )

    membership = ProjectMember(
        project_id=project_id,
        user_id=user_id,
        role=role,
    )
    
    await create_notification(
        db=db,
        recipient_id=ProjectMember.id,
        actor_id=current_user.id,
        notification_type="project_member_added",
        title="Added to a project",
        message=(
            f'{current_user.full_name} added you to '
            f'"{project.name}".'
        ),
        project_id=project.id,
        details={
            "role": role,
        },
    )

    db.add(membership)
    await db.commit()
    await db.refresh(membership)

    return membership


# ==========================================
# LIST PROJECT MEMBERS
# ==========================================

async def list_project_members(
    db: AsyncSession,
    project_id: UUID,
    current_user: User,
):

    project = await get_accessible_project(
        db,
        project_id,
        current_user,
    )

    result = await db.execute(
        select(ProjectMember)
        .where(
            ProjectMember.project_id == project.id
        )
        .order_by(ProjectMember.joined_at)
    )

    return result.scalars().all()


# ==========================================
# UPDATE MEMBER ROLE
# ==========================================

async def update_member_role(
    db: AsyncSession,
    project_id: UUID,
    user_id: UUID,
    current_user: User,
    role: str,
):

    project = await get_accessible_project(
        db,
        project_id,
        current_user,
    )

    await require_project_admin(
        db,
        project,
        current_user,
    )

    if user_id == project.owner_id:
        raise HTTPException(
            status_code=400,
            detail="Project owner role cannot be changed",
        )

    membership = await db.get(
        ProjectMember,
        (project_id, user_id),
    )

    if membership is None:
        raise HTTPException(
            status_code=404,
            detail="Project member not found",
        )

    membership.role = role

    await db.commit()
    await db.refresh(membership)

    return membership


# ==========================================
# REMOVE PROJECT MEMBER
# ==========================================

async def remove_project_member(
    db: AsyncSession,
    project_id: UUID,
    user_id: UUID,
    current_user: User,
):

    project = await get_accessible_project(
        db,
        project_id,
        current_user,
    )

    await require_project_admin(
        db,
        project,
        current_user,
    )

    if user_id == project.owner_id:
        raise HTTPException(
            status_code=400,
            detail="Project owner cannot be removed",
        )

    membership = await db.get(
        ProjectMember,
        (project_id, user_id),
    )

    if membership is None:
        raise HTTPException(
            status_code=404,
            detail="Project member not found",
        )

    await db.delete(membership)
    await db.commit()

    return {
        "message": "Project member removed successfully"
    }
