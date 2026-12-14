import uuid

from fastapi import (
    APIRouter,
    Depends,
    Query,
    status,
)

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db

from app.api.deps import get_current_user

from app.models.user import User

from app.schemas.notification import (
    NotificationListResponse,
    NotificationResponse,
    UnreadCountResponse,
)

from app.services.notification_service import (
    list_notifications,
    mark_notification_read,
    mark_all_notifications_read,
    get_unread_count,
    delete_notification,
)


router = APIRouter(
    prefix="/notifications",
    tags=["Notifications"],
)


@router.get(
    "",
    response_model=NotificationListResponse,
)
async def get_notifications(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    unread_only: bool = False,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    return await list_notifications(
        db,
        current_user,
        page,
        size,
        unread_only,
    )


@router.get(
    "/unread-count",
    response_model=UnreadCountResponse,
)
async def unread_count(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    count = await get_unread_count(
        db,
        current_user,
    )

    return {"unread_count": count}


@router.patch(
    "/{notification_id}/read",
    response_model=NotificationResponse,
)
async def read_notification(
    notification_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    return await mark_notification_read(
        db,
        current_user,
        notification_id,
    )


@router.patch("/read-all")
async def read_all_notifications(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    count = await mark_all_notifications_read(
        db,
        current_user,
    )

    return {
        "message": "All notifications marked as read",
        "updated_count": count,
    }


@router.delete("/{notification_id}")
async def remove_notification(
    notification_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    return await delete_notification(
        db,
        current_user,
        notification_id,
    )