import hashlib
import secrets

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.user import User
from app.models.password_reset import PasswordResetToken
from app.models.refresh_token import RefreshToken

from app.core.security import hash_password

def hash_reset_token(token: str):

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

async def request_password_reset(
    db: AsyncSession,
    email: str,
):

    result = await db.execute(
        select(User).where(User.email == email)
    )

    user = result.scalar_one_or_none()

    # Return the same response whether the user exists or not.
    if user is None:
        return {
            "message": "If the account exists, a reset email will be sent."
        }

    raw_token = secrets.token_urlsafe(48)

    reset_record = PasswordResetToken(
        user_id=user.id,
        token_hash=hash_reset_token(raw_token),
        expires_at=(
            datetime.now(timezone.utc)
            + timedelta(
                minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES
            )
        ),
    )

    db.add(reset_record)

    await db.commit()

    # Queue this email only after the transaction commits.
    from app.worker.tasks import send_password_reset_email

    send_password_reset_email.delay(
        user.email,
        user.full_name,
        raw_token,
    )

    return {
        "message": "If the account exists, a reset email will be sent."
    }

async def confirm_password_reset(
    db: AsyncSession,
    token: str,
    new_password: str,
):

    token_hash = hash_reset_token(token)

    result = await db.execute(
        select(PasswordResetToken)
        .where(
            PasswordResetToken.token_hash == token_hash
        )
        .with_for_update()
    )

    reset_record = result.scalar_one_or_none()

    now = datetime.now(timezone.utc)

    if reset_record is None or reset_record.used_at is not None:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired reset token",
        )

    if reset_record.expires_at <= now:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired reset token",
        )

    user_result = await db.execute(
        select(User).where(
            User.id == reset_record.user_id
        )
    )

    user = user_result.scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired reset token",
        )

    user.hashed_password = hash_password(new_password)

    reset_record.used_at = now

    # Invalidate all previous reset tokens for this user.
    await db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.id != reset_record.id,
            PasswordResetToken.used_at.is_(None),
        )
        .values(used_at=now)
    )

    # Revoke existing refresh sessions.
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
        "message": "Password reset successfully"
    }