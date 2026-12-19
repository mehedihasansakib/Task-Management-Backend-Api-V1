from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from app.core.config import settings
from app.models.user import User

def check_account_lock(user: User):

    now = datetime.now(timezone.utc)

    if user.locked_until is None:
        return

    locked_until = user.locked_until

    if locked_until.tzinfo is None:
        locked_until = locked_until.replace(
            tzinfo=timezone.utc
        )

    if locked_until > now:

        raise HTTPException(
            status_code=423,
            detail="Account temporarily locked. Try again later.",
        )

    # Lockout period has expired.
    user.locked_until = None
    user.failed_login_attempts = 0

def record_failed_login(user: User):

    user.failed_login_attempts += 1

    if (
        user.failed_login_attempts
        >= settings.MAX_LOGIN_ATTEMPTS
    ):

        user.locked_until = (
            datetime.now(timezone.utc)
            + timedelta(
                minutes=settings.ACCOUNT_LOCKOUT_MINUTES
            )
        )

def record_successful_login(user: User):

    user.failed_login_attempts = 0
    user.locked_until = None