import asyncio
import smtplib
from email.message import EmailMessage

from fastapi import HTTPException, status

from app.config.settings import get_settings


def _send_smtp_sync(to_email: str, otp: str) -> None:
    settings = get_settings()
    msg = EmailMessage()
    msg["Subject"] = "AfterBuy — Your password reset code"
    msg["From"] = settings.SMTP_FROM_EMAIL or settings.SMTP_USER
    msg["To"] = to_email
    msg.set_content(
        f"Your AfterBuy password reset verification code is: {otp}\n\n"
        "This code expires in 10 minutes. If you did not request a password reset, "
        "you can safely ignore this email."
    )

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
        server.starttls()
        server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.send_message(msg)


async def deliver_reset_otp(to_email: str, otp: str) -> bool:
    """
    Deliver a 6-digit OTP via SMTP if configured.
    Returns True if sent via SMTP, False if running in non-production without SMTP.
    Raises 503 in production if SMTP is not configured.
    """
    settings = get_settings()
    smtp_configured = bool(settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD)
    if not smtp_configured:
        if settings.APP_ENV == "production":
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Email OTP delivery is not configured on the server.",
            )
        return False

    await asyncio.to_thread(_send_smtp_sync, to_email, otp)
    return True
