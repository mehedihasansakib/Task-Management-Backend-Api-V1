
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.user import User
from app.api.deps import get_current_user

from app.schemas.comment import (
    CommentCreate,
    CommentUpdate,
    CommentResponse,
)

from app.services.comment_service import (
    create_comment,
    list_comments,
    update_comment,
    delete_comment,
)

router = APIRouter(
    prefix="/projects/{project_id}/tasks/{task_id}/comments",
    tags=["Task Comments"],
)

# CREATE COMMENT
@router.post(
    "",
    response_model=CommentResponse,
    status_code=201,
)
async def create(
    project_id: UUID,
    task_id: UUID,
    data: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await create_comment(
        db,
        project_id,
        task_id,
        current_user,
        data,
    )

# LIST COMMENTS
@router.get(
    "",
    response_model=list[CommentResponse],
)
async def list_all(
    project_id: UUID,
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await list_comments(
        db,
        project_id,
        task_id,
        current_user,
    )

# UPDATE COMMENT
@router.patch(
    "/{comment_id}",
    response_model=CommentResponse,
)
async def update(
    project_id: UUID,
    task_id: UUID,
    comment_id: UUID,
    data: CommentUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await update_comment(
        db,
        project_id,
        task_id,
        comment_id,
        current_user,
        data,
    )

# DELETE COMMENT
@router.delete("/{comment_id}")
async def delete(
    project_id: UUID,
    task_id: UUID,
    comment_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await delete_comment(
        db,
        project_id,
        task_id,
        comment_id,
        current_user,
    )