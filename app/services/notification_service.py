import math
import uuid

from datetime import datetime, timezone

from fastapi import HTTPException, status

from sqlalchemy import select, func, update

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import Notification
from app.models.user import User

from app.schemas.notification import (
    NotificationListResponse,
    NotificationResponse,
)


async def create_notification(
    db: AsyncSession,
    recipient_id: uuid.UUID,
    actor_id: uuid.UUID | None,
    notification_type: str,
    title: str,
    message: str,
    project_id: uuid.UUID | None = None,
    task_id: uuid.UUID | None = None,
    details: dict | None = None,
):

    if recipient_id == actor_id:
        return None

    notification = Notification(
        recipient_id=recipient_id,
        actor_id=actor_id,
        project_id=project_id,
        task_id=task_id,
        notification_type=notification_type,
        title=title,
        message=message,
        details=details,
    )

    db.add(notification)

    await db.flush()

    return notification


async def list_notifications(
    db: AsyncSession,
    user: User,
    page: int = 1,
    size: int = 20,
    unread_only: bool = False,
):

    query = select(Notification).where(
        Notification.recipient_id == user.id
    )

    if unread_only:
        query = query.where(
            Notification.is_read == False
        )

    count_query = select(func.count()).select_from(
        query.subquery()
    )

    total = await db.scalar(count_query)

    result = await db.execute(
        query
        .order_by(Notification.created_at.desc())
        .offset((page - 1) * size)
        .limit(size)
    )

    notifications = result.scalars().all()

    return NotificationListResponse(
        items=[
            NotificationResponse.model_validate(item)
            for item in notifications
        ],
        total=total or 0,
        page=page,
        size=size,
        pages=math.ceil((total or 0) / size),
    )


async def mark_notification_read(
    db: AsyncSession,
    user: User,
    notification_id: uuid.UUID,
):

    result = await db.execute(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.recipient_id == user.id,
        )
    )

    notification = result.scalar_one_or_none()

    if notification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found",
        )

    if not notification.is_read:

        notification.is_read = True

        notification.read_at = datetime.now(timezone.utc)

        await db.commit()

        await db.refresh(notification)

    return notification


async def mark_all_notifications_read(
    db: AsyncSession,
    user: User,
):

    now = datetime.now(timezone.utc)

    result = await db.execute(
        update(Notification)
        .where(
            Notification.recipient_id == user.id,
            Notification.is_read == False,
        )
        .values(
            is_read=True,
            read_at=now,
        )
    )

    await db.commit()

    return result.rowcount or 0


async def get_unread_count(
    db: AsyncSession,
    user: User,
):

    result = await db.scalar(
        select(func.count())
        .select_from(Notification)
        .where(
            Notification.recipient_id == user.id,
            Notification.is_read == False,
        )
    )

    return result or 0


async def delete_notification(
    db: AsyncSession,
    user: User,
    notification_id: uuid.UUID,
):

    result = await db.execute(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.recipient_id == user.id,
        )
    )

    notification = result.scalar_one_or_none()

    if notification is None:
        raise HTTPException(
            status_code=404,
            detail="Notification not found",
        )

    await db.delete(notification)

    await db.commit()

    return {"message": "Notification deleted successfully"}