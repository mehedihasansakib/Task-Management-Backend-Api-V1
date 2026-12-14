
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db

from app.models.user import User

from app.api.deps import (
    get_current_user,
    get_current_admin,
)

from app.schemas.user import (
    UserUpdate,
    UserDetailResponse,
    UserListResponse,
    PasswordChange,
)

from app.services.user_service import (
    get_user_profile,
    update_user_profile,
    change_user_password,
    get_all_users,
    get_user_by_id,
    deactivate_user,
    delete_user,
)


router = APIRouter(
    prefix="/users",
    tags=["User Management"],
)


# CURRENT USER PROFILE
@router.get(
    "/me",
    response_model=UserDetailResponse,
)
async def my_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await get_user_profile(db, current_user)


# UPDATE CURRENT USER
@router.patch(
    "/me",
    response_model=UserDetailResponse,
)
async def update_profile(
    data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await update_user_profile(
        db,
        current_user,
        data,
    )


# CHANGE PASSWORD
@router.patch("/me/password")
async def change_password(
    data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):

    return await change_user_password(
        db,
        current_user,
        data.current_password,
        data.new_password,
    )


# GET ALL USERS - ADMIN ONLY
@router.get(
    "",
    response_model=UserListResponse,
)
async def list_users(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    search: str | None = Query(None, max_length=100),
    is_active: bool | None = None,
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):

    return await get_all_users(
        db,
        page,
        size,
        search,
        is_active,
    )


# GET USER BY ID - ADMIN ONLY
@router.get(
    "/{user_id}",
    response_model=UserDetailResponse,
)
async def user_details(
    user_id: UUID,
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):

    return await get_user_by_id(db, user_id)


# DEACTIVATE USER - ADMIN ONLY
@router.patch("/{user_id}/deactivate")
async def deactivate(
    user_id: UUID,
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):

    return await deactivate_user(
        db,
        user_id,
        admin,
    )


# DELETE USER - ADMIN ONLY
@router.delete("/{user_id}")
async def remove_user(
    user_id: UUID,
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):

    return await delete_user(
        db,
        user_id,
        admin,
    )
