
import hashlib
import uuid

from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from fastapi import HTTPException, status

from app.models.user import User
from app.models.refresh_token import RefreshToken

from app.schemas.auth import UserRegister

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)

from app.services.login_security import (
    check_account_lock,
    record_failed_login,
    record_successful_login,
)


def hash_token(token: str) -> str:
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def unauthorized():
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"},
    )


# REGISTER USER
async def register_user(
    db: AsyncSession,
    data: UserRegister,
):

    user = User(
        full_name=data.full_name,
        email=data.email,
        hashed_password=hash_password(data.password),
    )

    db.add(user)

    try:
        await db.commit()
        await db.refresh(user)

    except IntegrityError:
        await db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Email already registered",
        )

    return user


# LOGIN USER
async def login_user(
    db: AsyncSession,
    email: str,
    password: str,
):

    result = await db.execute(
        select(User).where(User.email == email)
    )

    user = result.scalar_one_or_none()

    if user is None:
        raise unauthorized()

    if not user.is_active:
        raise unauthorized()

    # Check account lockout.
    check_account_lock(user)

    # Verify password.
    if not verify_password(
        password,
        user.hashed_password,
    ):

        record_failed_login(user)

        await db.commit()

        raise unauthorized()

    # Reset failed attempts after successful login.
    record_successful_login(user)

    # Generate tokens.
    access_token = create_access_token(
        str(user.id)
    )

    refresh_token = create_refresh_token(
        str(user.id)
    )

    # Decode refresh token to obtain expiration.
    payload = decode_token(refresh_token)

    if not payload or "exp" not in payload:
        await db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not create refresh token",
        )

    # Store only the hashed refresh token.
    token_record = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(refresh_token),
        expires_at=datetime.fromtimestamp(
            payload["exp"],
            tz=timezone.utc,
        ),
    )

    db.add(token_record)

    try:
        await db.commit()

    except Exception:
        await db.rollback()
        raise

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


# REFRESH ACCESS TOKEN
async def refresh_access_token(
    db: AsyncSession,
    token: str,
):

    try:
        payload = decode_token(token)

        if not payload:
            raise unauthorized()

        if payload.get("type") != "refresh":
            raise unauthorized()

        user_id = uuid.UUID(payload["sub"])

        if not payload.get("jti"):
            raise unauthorized()

    except HTTPException:
        raise

    except Exception:
        raise unauthorized()

    token_digest = hash_token(token)

    # Lock the token row to prevent concurrent rotation.
    result = await db.execute(
        select(RefreshToken)
        .where(
            RefreshToken.token_hash == token_digest,
            RefreshToken.user_id == user_id,
        )
        .with_for_update()
    )

    stored_token = result.scalar_one_or_none()

    if stored_token is None:
        raise unauthorized()

    now = datetime.now(timezone.utc)

    if stored_token.revoked_at is not None:
        raise unauthorized()

    if stored_token.expires_at <= now:
        raise unauthorized()

    user = await db.get(User, user_id)

    if user is None or not user.is_active:
        raise unauthorized()

    # Generate new tokens.
    new_access = create_access_token(str(user.id))

    new_refresh = create_refresh_token(str(user.id))

    new_payload = decode_token(new_refresh)

    if not new_payload or "exp" not in new_payload:
        raise HTTPException(
            status_code=500,
            detail="Could not create refresh token",
        )

    # Revoke old refresh token.
    stored_token.revoked_at = now

    # Save replacement refresh token.
    new_record = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(new_refresh),
        expires_at=datetime.fromtimestamp(
            new_payload["exp"],
            tz=timezone.utc,
        ),
    )

    db.add(new_record)

    try:
        await db.commit()

    except Exception:
        await db.rollback()
        raise

    return {
        "access_token": new_access,
        "refresh_token": new_refresh,
        "token_type": "bearer",
    }


# LOGOUT FROM ONE DEVICE
async def logout_user(
    db: AsyncSession,
    token: str,
):

    try:
        payload = decode_token(token)

        if not payload:
            raise unauthorized()

        if payload.get("type") != "refresh":
            raise unauthorized()

        user_id = uuid.UUID(payload["sub"])

    except HTTPException:
        raise

    except Exception:
        raise unauthorized()

    result = await db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.token_hash == hash_token(token),
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(
            revoked_at=datetime.now(timezone.utc)
        )
    )

    await db.commit()

    if result.rowcount == 0:
        raise unauthorized()

    return {
        "message": "Logged out successfully"
    }


# LOGOUT FROM ALL DEVICES
async def logout_all_devices(
    db: AsyncSession,
    user: User,
):

    now = datetime.now(timezone.utc)

    await db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.user_id == user.id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(
            revoked_at=now
        )
    )

    await db.commit()

    return {
        "message": "Logged out from all devices successfully"
    }
