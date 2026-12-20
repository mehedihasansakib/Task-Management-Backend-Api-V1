from fastapi import Depends, HTTPException, status

from app.api.deps import get_current_user
from app.models.user import User


async def get_current_active_user(
    current_user: User = Depends(get_current_user),
):

    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive account",
        )

    return current_user

async def get_current_superuser(
    current_user: User = Depends(get_current_active_user),
):

    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required",
        )

    return current_user