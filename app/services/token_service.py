import uuid

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.token_utils import (
    create_access_token,
    generate_refresh_token,
    hash_refresh_token,
)

from app.models.refresh_token import RefreshToken
from app.models.user import User


def refresh_expiry():

    return datetime.now(timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )


async def issue_token_pair(
    db: AsyncSession,
    user: User,
    family_id: uuid.UUID | None = None,
):

    raw_refresh_token = generate_refresh_token()

    token_record = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(raw_refresh_token),
        family_id=family_id or uuid.uuid4(),
        expires_at=refresh_expiry(),
    )

    db.add(token_record)

    await db.flush()

    return {
        "access_token": create_access_token(str(user.id)),
        "refresh_token": raw_refresh_token,
        "token_type": "bearer",
    }


async def rotate_refresh_token(
    db: AsyncSession,
    raw_token: str,
):

    token_hash = hash_refresh_token(raw_token)

    result = await db.execute(
        select(RefreshToken)
        .where(RefreshToken.token_hash == token_hash)
        .with_for_update()
    )

    stored_token = result.scalar_one_or_none()

    if stored_token is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid refresh token",
        )

    now = datetime.now(timezone.utc)

    # Detect reuse of an already revoked token.
    if stored_token.revoked_at is not None:

        await db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.family_id == stored_token.family_id
            )
            .values(revoked_at=now)
        )

        await db.commit()

        raise HTTPException(
            status_code=401,
            detail="Refresh token reuse detected. Please log in again.",
        )

    if stored_token.expires_at <= now:

        stored_token.revoked_at = now

        await db.commit()

        raise HTTPException(
            status_code=401,
            detail="Refresh token expired",
        )

    user_result = await db.execute(
        select(User).where(
            User.id == stored_token.user_id
        )
    )

    user = user_result.scalar_one_or_none()

    if user is None or not user.is_active:

        stored_token.revoked_at = now

        await db.commit()

        raise HTTPException(
            status_code=401,
            detail="User account is unavailable",
        )

    # Revoke the old token before issuing a new one.
    stored_token.revoked_at = now

    token_pair = await issue_token_pair(
        db,
        user,
        family_id=stored_token.family_id,
    )

    await db.commit()

    return token_pair

async def revoke_all_refresh_tokens(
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
        .values(revoked_at=now)
    )

    await db.commit()

    return {
        "message": "Logged out from all devices successfully"
    }