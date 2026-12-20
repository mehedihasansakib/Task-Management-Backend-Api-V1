import asyncio

from celery import shared_task

from app.core.email import send_email


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def send_password_reset_email(
    self,
    email: str,
    full_name: str,
    token: str,
):

    reset_link = (
        f"https://your-frontend-domain.com/reset-password"
        f"?token={token}"
    )

    asyncio.run(
        send_email(
            recipient=email,
            subject="Reset your password",
            body=(
                f"Hello {full_name},\n\n"
                "You requested a password reset.\n\n"
                f"Use this link to reset your password:\n{reset_link}\n\n"
                "This link expires in 30 minutes.\n"
                "If you did not request this, ignore this email."
            ),
        )
    )