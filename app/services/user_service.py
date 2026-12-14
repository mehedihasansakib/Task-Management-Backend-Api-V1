
from uuid import UUID
from datetime import datetime, timezone

from math import ceil

from sqlalchemy import select, func, or_, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from fastapi import HTTPException

from app.models.user import User
from app.models.refresh_token import RefreshToken

from app.schemas.user import UserUpdate

from app.core.security import (
    hash_password,
    verify_password,
)


# GET CURRENT USER PROFILE
async def get_user_profile(
    db: AsyncSession,
    user: User,
):

    return user


# UPDATE USER PROFILE
async def update_user_profile(
    db: AsyncSession,
    user: User,
    data: UserUpdate,
):

    update_data = data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No fields provided for update",
        )

    for field, value in update_data.items():

        if value is None:
            raise HTTPException(
                status_code=422,
                detail=f"{field} cannot be null",
            )

        if field == "email":
            value = value.strip().lower()

        setattr(user, field, value)

    try:
        await db.commit()
        await db.refresh(user)

    except IntegrityError:
        await db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Email address is already in use",
        )

    return user


# CHANGE PASSWORD
async def change_user_password(
    db: AsyncSession,
    user: User,
    current_password: str,
    new_password: str,
):

    if not verify_password(
        current_password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=400,
            detail="Current password is incorrect",
        )

    if verify_password(
        new_password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=400,
            detail="New password must be different",
        )

    user.hashed_password = hash_password(new_password)

    # Revoke all refresh tokens for this user
    await db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.user_id == user.id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=datetime.now(timezone.utc))
    )

    await db.commit()

    return {
        "message": "Password changed successfully. Please log in again."
    }


# GET ALL USERS WITH PAGINATION AND SEARCH
async def get_all_users(
    db: AsyncSession,
    page: int = 1,
    size: int = 10,
    search: str | None = None,
    is_active: bool | None = None,
):

    query = select(User)

    if search:

        search_term = f"%{search.strip()}%"

        query = query.where(
            or_(
                User.full_name.ilike(search_term),
                User.email.ilike(search_term),
            )
        )

    if is_active is not None:

        query = query.where(
            User.is_active == is_active
        )

    count_query = select(func.count()).select_from(
        query.order_by(None).subquery()
    )

    total = await db.scalar(count_query)

    offset = (page - 1) * size

    result = await db.execute(
        query
        .order_by(User.created_at.desc(), User.id)
        .offset(offset)
        .limit(size)
    )

    users = result.scalars().all()

    return {
        "items": users,
        "total": total,
        "page": page,
        "size": size,
        "pages": ceil(total / size) if total else 0,
    }


# GET USER BY ID
async def get_user_by_id(
    db: AsyncSession,
    user_id: UUID,
):

    user = await db.get(User, user_id)

    if user is None:

        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    return user


# DEACTIVATE USER
async def deactivate_user(
    db: AsyncSession,
    user_id: UUID,
    current_admin: User,
):

    if user_id == current_admin.id:
        raise HTTPException(
            status_code=400,
            detail="Administrators cannot deactivate themselves",
        )

    user = await get_user_by_id(db, user_id)

    if not user.is_active:
        raise HTTPException(
            status_code=400,
            detail="User is already inactive",
        )

    user.is_active = False

    # Revoke refresh tokens
    await db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.user_id == user.id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=datetime.now(timezone.utc))
    )

    await db.commit()

    return {
        "message": "User deactivated successfully"
    }


# DELETE USER
async def delete_user(
    db: AsyncSession,
    user_id: UUID,
    current_admin: User,
):

    if user_id == current_admin.id:
        raise HTTPException(
            status_code=400,
            detail="Administrators cannot delete themselves",
        )

    user = await get_user_by_id(db, user_id)

    # Our existing foreign-key relationships preserve
    # project ownership, task authorship and comment authorship.
    # Therefore we deactivate rather than hard-delete.
    if user.is_active:
        user.is_active = False

    await db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.user_id == user.id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=datetime.now(timezone.utc))
    )

    await db.commit()

    return {
        "message": "User account deactivated successfully"
    }
