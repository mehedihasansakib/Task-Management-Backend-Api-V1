
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.user import User

from app.api.deps import get_current_user

from app.schemas.project import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    ProjectListResponse,
    ProjectMemberCreate,
    ProjectMemberUpdate,
    ProjectMemberResponse,
)

from app.services.project_service import (
    create_project,
    list_projects,
    get_project,
    update_project,
    delete_project,
    add_project_member,
    list_project_members,
    update_member_role,
    remove_project_member,
)


router = APIRouter(
    prefix="/projects",
    tags=["Project Management"],
)


# ==========================================
# CREATE PROJECT
# ==========================================

@router.post(
    "",
    response_model=ProjectResponse,
    status_code=201,
)
async def create(
    data: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await create_project(
        db,
        current_user,
        data,
    )


# ==========================================
# LIST MY PROJECTS
# ==========================================

@router.get(
    "",
    response_model=ProjectListResponse,
)
async def list_my_projects(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    search: str | None = Query(None, max_length=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await list_projects(
        db,
        current_user,
        page,
        size,
        search,
    )


# ==========================================
# GET PROJECT DETAILS
# ==========================================

@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
)
async def details(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await get_project(
        db,
        project_id,
        current_user,
    )


# ==========================================
# UPDATE PROJECT
# ==========================================

@router.patch(
    "/{project_id}",
    response_model=ProjectResponse,
)
async def update(
    project_id: UUID,
    data: ProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await update_project(
        db,
        project_id,
        current_user,
        data,
    )


# ==========================================
# DELETE PROJECT
# ==========================================

@router.delete("/{project_id}")
async def delete(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await delete_project(
        db,
        project_id,
        current_user,
    )


# ==========================================
# ADD PROJECT MEMBER
# ==========================================

@router.post(
    "/{project_id}/members",
    response_model=ProjectMemberResponse,
    status_code=201,
)
async def add_member(
    project_id: UUID,
    data: ProjectMemberCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await add_project_member(
        db,
        project_id,
        current_user,
        data.user_id,
        data.role,
    )


# ==========================================
# LIST PROJECT MEMBERS
# ==========================================

@router.get(
    "/{project_id}/members",
    response_model=list[ProjectMemberResponse],
)
async def members(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await list_project_members(
        db,
        project_id,
        current_user,
    )


# ==========================================
# UPDATE MEMBER ROLE
# ==========================================

@router.patch(
    "/{project_id}/members/{user_id}",
    response_model=ProjectMemberResponse,
)
async def update_member(
    project_id: UUID,
    user_id: UUID,
    data: ProjectMemberUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await update_member_role(
        db,
        project_id,
        user_id,
        current_user,
        data.role,
    )


# ==========================================
# REMOVE MEMBER
# ==========================================

@router.delete(
    "/{project_id}/members/{user_id}",
)
async def remove_member(
    project_id: UUID,
    user_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await remove_project_member(
        db,
        project_id,
        user_id,
        current_user,
    )
