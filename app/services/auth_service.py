
import hashlib
import hmac
import uuid

from datetime import datetime, timedelta, timezone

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

from app.core.config import settings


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

    if not user or not verify_password(
        password,
        user.hashed_password
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="Account is inactive",
        )

    access_token = create_access_token(
        str(user.id)
    )

    refresh_token = create_refresh_token(
        str(user.id)
    )

    refresh_payload = decode_token(refresh_token)

    token_record = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(refresh_token),
        expires_at=datetime.fromtimestamp(
            refresh_payload["exp"],
            tz=timezone.utc,
        ),
    )

    db.add(token_record)
    await db.commit()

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

        if payload.get("type") != "refresh":
            raise unauthorized()

        user_id = uuid.UUID(payload["sub"])

        if not payload.get("jti"):
            raise unauthorized()

    except Exception:
        raise unauthorized()

    token_digest = hash_token(token)

    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_digest,
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > datetime.now(timezone.utc),
        )
    )

    stored_token = result.scalar_one_or_none()

    if stored_token is None:
        raise unauthorized()

    user = await db.get(User, user_id)

    if user is None or not user.is_active:
        raise unauthorized()

    # Create new tokens
    new_access = create_access_token(str(user.id))
    new_refresh = create_refresh_token(str(user.id))

    new_payload = decode_token(new_refresh)

    # Atomically revoke the old token
    revoke_result = await db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.id == stored_token.id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=datetime.now(timezone.utc))
    )

    if revoke_result.rowcount != 1:
        await db.rollback()
        raise unauthorized()

    new_record = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(new_refresh),
        expires_at=datetime.fromtimestamp(
            new_payload["exp"],
            tz=timezone.utc,
        ),
    )

    db.add(new_record)
    await db.commit()

    return {
        "access_token": new_access,
        "refresh_token": new_refresh,
        "token_type": "bearer",
    }


# LOGOUT USER
async def logout_user(
    db: AsyncSession,
    token: str,
):

    try:
        payload = decode_token(token)

        if payload.get("type") != "refresh":
            raise unauthorized()

        user_id = uuid.UUID(payload["sub"])

    except Exception:
        raise unauthorized()

    result = await db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.token_hash == hash_token(token),
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=datetime.now(timezone.utc))
    )

    await db.commit()

    return {"message": "Logged out successfully"}
