
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi_limiter.depends import RateLimiter
from pyrate_limiter import Limiter, Rate, Duration
from app.db.session import get_db
from app.api.deps import get_current_user
from app.models.user import User

from app.schemas.auth import (
    UserRegister,
    UserResponse,
    LoginRequest,
    TokenResponse,
    RefreshRequest,
    LogoutRequest,
)

from app.schemas.password_reset import (
    PasswordResetRequest,
    PasswordResetConfirm,
)

from app.services.auth_service import (
    register_user,
    login_user,
    refresh_access_token,
    logout_user,
    logout_all_devices,
)

from app.services.password_reset_service import (
    request_password_reset,
    confirm_password_reset,
)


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
login_limiter = Limiter(
    Rate(5, Duration.MINUTE)
)

@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[
        Depends(
            RateLimiter(limiter=login_limiter)
        )
    ],
)
async def login(
    data: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    return await login_user(db, data)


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


# LOGOUT FROM ONE DEVICE
@router.post("/logout")
async def logout(
    data: LogoutRequest,
    db: AsyncSession = Depends(get_db),
):
    return await logout_user(
        db,
        data.refresh_token,
    )


# LOGOUT FROM ALL DEVICES
@router.post("/logout-all")
async def logout_all(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await logout_all_devices(
        db,
        current_user,
    )


# CURRENT USER
@router.get(
    "/me",
    response_model=UserResponse,
)
async def get_me(
    current_user: User = Depends(get_current_user),
):
    return current_user


# REQUEST PASSWORD RESET
@router.post("/password-reset/request")
async def password_reset_request(
    payload: PasswordResetRequest,
    db: AsyncSession = Depends(get_db),
):
    return await request_password_reset(
        db,
        payload.email,
    )


# CONFIRM PASSWORD RESET
@router.post("/password-reset/confirm")
async def password_reset_confirm(
    payload: PasswordResetConfirm,
    db: AsyncSession = Depends(get_db),
):
    return await confirm_password_reset(
        db,
        payload.token,
        payload.new_password,
    )
