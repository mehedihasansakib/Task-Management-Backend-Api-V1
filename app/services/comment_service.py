
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.comment import Comment
from app.models.task import Task
from app.models.user import User

from app.schemas.comment import (
    CommentCreate,
    CommentUpdate,
)

from app.services.task_service import get_task_project
from app.services.activity_service import record_activity
from app.services.notification_service import create_notification

# ==========================================
# GET TASK AND CHECK PROJECT ACCESS
# ==========================================

async def get_accessible_task(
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
# CREATE COMMENT
# ==========================================

async def create_comment(
    db: AsyncSession,
    project_id: UUID,
    task_id: UUID,
    user: User,
    data: CommentCreate,
):

    task = await get_accessible_task(
        db,
        project_id,
        task_id,
        user,
    )

    _, role = await get_task_project(
        db,
        project_id,
        user,
    )

    if role == "viewer":
        raise HTTPException(
            status_code=403,
            detail="Viewers cannot create comments",
        )

    content = data.content.strip()

    if not content:
        raise HTTPException(
            status_code=422,
            detail="Comment cannot be empty",
        )

    comment = Comment(
        content=content,
        task_id=task.id,
        author_id=user.id,
    )

    db.add(comment)

    await db.flush()
    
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
            notification_type="comment_added",
            title="New task comment",
            message=(
                f'{user.full_name} commented on '
                f'"{task.title}".'
            ),
            project_id=task.project_id,
            task_id=task.id,
            details={
                "comment_id": str(comment.id),
            },
        )

    await record_activity(
        db,
        task_id=task.id,
        actor_id=user.id,
        action="comment_created",
        details={
            "comment_id": str(comment.id),
        },
    )

    await db.commit()
    await db.refresh(comment)

    return comment

# ==========================================
# LIST TASK COMMENTS
# ==========================================

async def list_comments(
    db: AsyncSession,
    project_id: UUID,
    task_id: UUID,
    user: User,
):

    await get_accessible_task(
        db,
        project_id,
        task_id,
        user,
    )

    result = await db.execute(
        select(Comment)
        .where(Comment.task_id == task_id)
        .order_by(Comment.created_at.asc())
    )

    return result.scalars().all()

# ==========================================
# UPDATE COMMENT
# ==========================================

async def update_comment(
    db: AsyncSession,
    project_id: UUID,
    task_id: UUID,
    comment_id: UUID,
    user: User,
    data: CommentUpdate,
):

    await get_accessible_task(
        db,
        project_id,
        task_id,
        user,
    )

    comment = await db.scalar(
        select(Comment).where(
            Comment.id == comment_id,
            Comment.task_id == task_id,
        )
    )

    if comment is None:
        raise HTTPException(
            status_code=404,
            detail="Comment not found",
        )

    if comment.author_id != user.id:
        raise HTTPException(
            status_code=403,
            detail="Only the comment author can edit it",
        )

    content = data.content.strip()

    if not content:
        raise HTTPException(
            status_code=422,
            detail="Comment cannot be empty",
        )

    comment.content = content
    
    await record_activity(
        db,
        task_id=task_id,
        actor_id=user.id,
        action="comment_updated",
        details={
            "comment_id": str(comment.id),
        },
    )

    await db.commit()
    await db.refresh(comment)

    return comment

# ==========================================
# DELETE COMMENT
# ==========================================

async def delete_comment(
    db: AsyncSession,
    project_id: UUID,
    task_id: UUID,
    comment_id: UUID,
    user: User,
):

    await get_accessible_task(
        db,
        project_id,
        task_id,
        user,
    )

    comment = await db.scalar(
        select(Comment).where(
            Comment.id == comment_id,
            Comment.task_id == task_id,
        )
    )

    if comment is None:
        raise HTTPException(
            status_code=404,
            detail="Comment not found",
        )

    _, role = await get_task_project(
        db,
        project_id,
        user,
    )

    is_author = comment.author_id == user.id
    is_admin = role in ("owner", "admin")

    if not (is_author or is_admin):
        raise HTTPException(
            status_code=403,
            detail="You cannot delete this comment",
        )
        
    await record_activity(
        db,
        task_id=task_id,
        actor_id=user.id,
        action="comment_deleted",
        details={
            "comment_id": str(comment.id),
        },
    )

    await db.delete(comment)
    await db.commit()

    return {
        "message": "Comment deleted successfully"
    }