
from fastapi import APIRouter, Depends

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db

from app.schemas.auth import (
    UserRegister,
    UserResponse,
    LoginRequest,
    TokenResponse,
    RefreshRequest,
    LogoutRequest,
)

from app.services.auth_service import (
    register_user,
    login_user,
    refresh_access_token,
    logout_user,
)

from app.api.deps import get_current_user


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


# REGISTER
@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201,
)
async def register(
    data: UserRegister,
    db: AsyncSession = Depends(get_db),
):

    return await register_user(db, data)


# LOGIN
@router.post(
    "/login",
    response_model=TokenResponse,
)
async def login(
    data: LoginRequest,
    db: AsyncSession = Depends(get_db),
):

    return await login_user(
        db,
        data.email,
        data.password,
    )


# REFRESH TOKEN
@router.post(
    "/refresh",
    response_model=TokenResponse,
)
async def refresh(
    data: RefreshRequest,
    db: AsyncSession = Depends(get_db),
):

    return await refresh_access_token(
        db,
        data.refresh_token,
    )


# LOGOUT
@router.post("/logout")
async def logout(
    data: LogoutRequest,
    db: AsyncSession = Depends(get_db),
):

    return await logout_user(
        db,
        data.refresh_token,
    )


# CURRENT USER
@router.get(
    "/me",
    response_model=UserResponse,
)
async def get_me(
    current_user=Depends(get_current_user),
):

    return current_user
