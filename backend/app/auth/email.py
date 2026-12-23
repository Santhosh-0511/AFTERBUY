import asyncio
import smtplib
from email.message import EmailMessage

import httpx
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


async def _send_via_resend_https(to_email: str, otp: str, api_key: str, from_email: str) -> None:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "from": from_email or "AfterBuy <onboarding@resend.dev>",
                "to": [to_email],
                "subject": "AfterBuy — Your password reset code",
                "text": (
                    f"Your AfterBuy password reset verification code is: {otp}\n\n"
                    "This code expires in 10 minutes. If you did not request a password reset, "
                    "you can safely ignore this email."
                ),
            },
        )
        if resp.status_code not in (200, 201):
            detail = "Failed to send verification email."
            try:
                err = resp.json()
                if isinstance(err.get("message"), str):
                    detail = err["message"]
            except Exception:
                pass
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=detail)


async def deliver_reset_otp(to_email: str, otp: str) -> bool:
    """
    Deliver a 6-digit OTP via Resend HTTPS API (for Resend keys) or SMTP.
    Returns True if delivered, False if running in non-production without email config.
    Raises 503 in production if email delivery is not configured.
    """
    settings = get_settings()
    is_resend = (
        settings.SMTP_HOST.strip().lower() == "smtp.resend.com"
        or settings.SMTP_PASSWORD.strip().startswith("re_")
    )
    if is_resend and settings.SMTP_PASSWORD.strip():
        await _send_via_resend_https(
            to_email,
            otp,
            settings.SMTP_PASSWORD.strip(),
            settings.SMTP_FROM_EMAIL.strip(),
        )
        return True

    smtp_configured = bool(settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD)
    if not smtp_configured:
        if settings.APP_ENV == "production":
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Email OTP delivery is not configured on the server.",
            )
        return False

    try:
        await asyncio.to_thread(_send_smtp_sync, to_email, otp)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"SMTP delivery failed: {exc}",
        ) from exc
    return True
