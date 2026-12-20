
from uuid import UUID

from pydantic import BaseModel


class TaskStatistics(BaseModel):
    total: int
    todo: int
    in_progress: int
    completed: int
    overdue: int


class DistributionItem(BaseModel):
    name: str
    count: int


class DashboardOverviewResponse(BaseModel):
    total_projects: int
    task_statistics: TaskStatistics
    status_distribution: list[DistributionItem]
    priority_distribution: list[DistributionItem]


class ProjectDashboardResponse(BaseModel):
    project_id: UUID
    project_name: str
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    overdue_tasks: int
    progress_percentage: float
    status_distribution: list[DistributionItem]
    priority_distribution: list[DistributionItem]


class MyTasksDashboardResponse(BaseModel):
    total_assigned: int
    todo: int
    in_progress: int
    completed: int
    overdue: int
