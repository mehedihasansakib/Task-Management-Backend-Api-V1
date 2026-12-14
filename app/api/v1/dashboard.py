
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.user import User
from app.api.deps import get_current_user

from app.schemas.dashboard import (
    DashboardOverviewResponse,
    ProjectDashboardResponse,
    MyTasksDashboardResponse,
)

from app.services.dashboard_service import (
    get_dashboard_overview,
    get_project_dashboard,
    get_my_tasks_dashboard,
)

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"],
)

# ==========================================
# OVERALL DASHBOARD
# ==========================================

@router.get(
    "/overview",
    response_model=DashboardOverviewResponse,
)
async def overview(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await get_dashboard_overview(
        db,
        current_user,
    )

# ==========================================
# PROJECT DASHBOARD
# ==========================================

@router.get(
    "/projects/{project_id}",
    response_model=ProjectDashboardResponse,
)
async def project_dashboard(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await get_project_dashboard(
        db,
        project_id,
        current_user,
    )

# ==========================================
# MY TASKS DASHBOARD
# ==========================================

@router.get(
    "/my-tasks",
    response_model=MyTasksDashboardResponse,
)
async def my_tasks(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await get_my_tasks_dashboard(
        db,
        current_user,
    )