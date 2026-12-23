import hmac
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth.email import deliver_reset_otp
from app.auth.schemas import LoginRequest, RegisterRequest, TokenResponse
from app.config.settings import get_settings
from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.users.models import AuditLog, PasswordResetOTP, RefreshToken, User, UserPreference
from app.users.schemas import UserOut


async def _issue_token_pair(
    db: AsyncSession,
    user: User,
    family_id: uuid.UUID | None = None,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> tuple[TokenResponse, RefreshToken]:
    settings = get_settings()
    access_token, expires_in = create_access_token(user.id, user.email)
    raw_refresh = generate_refresh_token()
    refresh_record = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(raw_refresh),
        family_id=family_id or uuid.uuid4(),
        expires_at=datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        user_agent=user_agent,
        ip_address=ip_address,
    )
    db.add(refresh_record)
    await db.flush()

    return (
        TokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh,
            expires_in=expires_in,
            user=UserOut.model_validate(user),
        ),
        refresh_record,
    )


async def register_user(
    db: AsyncSession,
    payload: RegisterRequest,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> TokenResponse:
    normalized_email = payload.email.strip().lower()
    existing = await db.execute(select(User).where(User.email == normalized_email))
    if existing.scalar_one_or_none():
        raise ConflictError("An account with this email already exists")

    user = User(
        email=normalized_email,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name.strip(),
        timezone=payload.timezone.strip(),
        preferred_currency=payload.preferred_currency.upper(),
    )
    db.add(user)
    await db.flush()

    prefs = UserPreference(user_id=user.id)
    db.add(prefs)
    await db.flush()

    # Reload with preferences for response serialization
    result = await db.execute(
        select(User).options(selectinload(User.preferences)).where(User.id == user.id)
    )
    user = result.scalar_one()

    token_response, _ = await _issue_token_pair(
        db, user, user_agent=user_agent, ip_address=ip_address
    )
    db.add(
        AuditLog(
            user_id=user.id,
            action="auth.registered",
            entity_type="user",
            entity_id=str(user.id),
            ip_address=ip_address,
        )
    )
    await db.commit()
    return token_response


async def login_user(
    db: AsyncSession,
    payload: LoginRequest,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> TokenResponse:
    normalized_email = payload.email.strip().lower()
    result = await db.execute(
        select(User).options(selectinload(User.preferences)).where(User.email == normalized_email)
    )
    user = result.scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise UnauthorizedError("Invalid email or password")
    if not user.is_active:
        raise UnauthorizedError("Account is inactive")

    token_response, _ = await _issue_token_pair(
        db, user, user_agent=user_agent, ip_address=ip_address
    )
    db.add(
        AuditLog(
            user_id=user.id,
            action="auth.logged_in",
            entity_type="user",
            entity_id=str(user.id),
            ip_address=ip_address,
        )
    )
    await db.commit()
    return token_response


async def refresh_access_token(
    db: AsyncSession,
    raw_refresh_token: str,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> TokenResponse:
    token_digest = hash_token(raw_refresh_token)
    result = await db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_digest))
    stored_token = result.scalar_one_or_none()
    if not stored_token:
        raise UnauthorizedError("Invalid refresh token")

    now = datetime.now(UTC)

    # Refresh token reuse detection: revoke the entire token family if a revoked token is replayed
    if stored_token.revoked_at is not None:
        await db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.family_id == stored_token.family_id, RefreshToken.revoked_at.is_(None)
            )
            .values(revoked_at=now)
        )
        db.add(
            AuditLog(
                user_id=stored_token.user_id,
                action="auth.refresh_token_reuse_detected",
                entity_type="refresh_token",
                entity_id=str(stored_token.id),
                ip_address=ip_address,
            )
        )
        await db.commit()
        raise UnauthorizedError("Refresh token has been revoked")

    expires_at = stored_token.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at <= now:
        stored_token.revoked_at = now
        await db.commit()
        raise UnauthorizedError("Refresh token has expired")

    user_result = await db.execute(
        select(User).options(selectinload(User.preferences)).where(User.id == stored_token.user_id)
    )
    user = user_result.scalar_one_or_none()
    if not user or not user.is_active:
        raise UnauthorizedError("User account is unavailable")

    token_response, new_record = await _issue_token_pair(
        db,
        user,
        family_id=stored_token.family_id,
        user_agent=user_agent,
        ip_address=ip_address,
    )
    stored_token.revoked_at = now
    stored_token.replaced_by_id = new_record.id
    await db.commit()
    return token_response


async def logout_user(db: AsyncSession, raw_refresh_token: str) -> None:
    token_digest = hash_token(raw_refresh_token)
    result = await db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_digest))
    stored_token = result.scalar_one_or_none()
    if stored_token and stored_token.revoked_at is None:
        stored_token.revoked_at = datetime.now(UTC)
        db.add(
            AuditLog(
                user_id=stored_token.user_id,
                action="auth.logged_out",
                entity_type="refresh_token",
                entity_id=str(stored_token.id),
            )
        )
        await db.commit()


async def login_with_google_code(
    db: AsyncSession,
    code: str,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> TokenResponse:
    settings = get_settings()
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        raise UnauthorizedError("Google Sign-In is not configured on the server")

    async with httpx.AsyncClient(timeout=15) as client:
        token_resp = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
        )
        if token_resp.status_code != 200:
            raise UnauthorizedError("Failed to exchange Google authorization code")
        google_access = token_resp.json().get("access_token")
        if not google_access:
            raise UnauthorizedError("Missing Google access token")

        userinfo_resp = await client.get(
            "https://www.googleapis.com/oauth2/v3/userinfo",
            headers={"Authorization": f"Bearer {google_access}"},
        )
        if userinfo_resp.status_code != 200:
            raise UnauthorizedError("Failed to fetch Google user profile")
        info = userinfo_resp.json()

    email = (info.get("email") or "").strip().lower()
    if not email:
        raise UnauthorizedError("Google account did not provide an email address")

    result = await db.execute(
        select(User).options(selectinload(User.preferences)).where(User.email == email)
    )
    user = result.scalar_one_or_none()
    if not user:
        user = User(
            email=email,
            password_hash=hash_password(secrets.token_urlsafe(32)),
            display_name=(info.get("name") or email.split("@")[0])[:120],
            is_email_verified=bool(info.get("email_verified", False)),
        )
        db.add(user)
        await db.flush()
        db.add(UserPreference(user_id=user.id))
        await db.flush()
        result = await db.execute(
            select(User).options(selectinload(User.preferences)).where(User.id == user.id)
        )
        user = result.scalar_one()
    elif not user.is_active:
        raise UnauthorizedError("Account is inactive")

    token_response, _ = await _issue_token_pair(
        db, user, user_agent=user_agent, ip_address=ip_address
    )
    db.add(
        AuditLog(
            user_id=user.id,
            action="auth.google_login",
            entity_type="user",
            entity_id=str(user.id),
            ip_address=ip_address,
        )
    )
    await db.commit()
    return token_response


async def request_password_reset_otp(
    db: AsyncSession, email: str, ip_address: str | None = None
) -> dict:
    normalized_email = email.strip().lower()
    user = (
        await db.execute(select(User).where(User.email == normalized_email))
    ).scalar_one_or_none()

    if not user or not user.is_active:
        return {"message": "If an account exists for that email, a 6-digit code has been sent."}

    now = datetime.now(UTC)
    await db.execute(
        update(PasswordResetOTP)
        .where(PasswordResetOTP.user_id == user.id, PasswordResetOTP.used_at.is_(None))
        .values(used_at=now)
    )

    otp = f"{secrets.randbelow(1_000_000):06d}"
    otp_digest = hash_token(f"{normalized_email}:{otp}")
    db.add(
        PasswordResetOTP(
            user_id=user.id,
            otp_hash=otp_digest,
            expires_at=now + timedelta(minutes=10),
        )
    )
    db.add(
        AuditLog(
            user_id=user.id,
            action="auth.password_reset_requested",
            entity_type="user",
            entity_id=str(user.id),
            ip_address=ip_address,
        )
    )
    await db.commit()

    sent_via_smtp = await deliver_reset_otp(normalized_email, otp)
    resp: dict = {"message": "If an account exists for that email, a 6-digit code has been sent."}
    if not sent_via_smtp and get_settings().APP_ENV != "production":
        resp["dev_otp"] = otp
    return resp


async def reset_password_with_otp(
    db: AsyncSession,
    email: str,
    otp: str,
    new_password: str,
    ip_address: str | None = None,
) -> None:
    normalized_email = email.strip().lower()
    user = (
        await db.execute(select(User).where(User.email == normalized_email))
    ).scalar_one_or_none()
    if not user or not user.is_active:
        raise UnauthorizedError("Invalid or expired verification code")

    record = (
        await db.execute(
            select(PasswordResetOTP)
            .where(PasswordResetOTP.user_id == user.id, PasswordResetOTP.used_at.is_(None))
            .order_by(PasswordResetOTP.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if not record:
        raise UnauthorizedError("Invalid or expired verification code")

    now = datetime.now(UTC)
    expires_at = record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at <= now or record.attempts >= 5:
        record.used_at = now
        await db.commit()
        raise UnauthorizedError("Verification code expired or too many attempts")

    expected_digest = hash_token(f"{normalized_email}:{otp.strip()}")
    if not hmac.compare_digest(record.otp_hash, expected_digest):
        record.attempts += 1
        if record.attempts >= 5:
            record.used_at = now
        await db.commit()
        raise UnauthorizedError("Invalid verification code")

    record.used_at = now
    user.password_hash = hash_password(new_password)
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    db.add(
        AuditLog(
            user_id=user.id,
            action="auth.password_reset_completed",
            entity_type="user",
            entity_id=str(user.id),
            ip_address=ip_address,
        )
    )
    await db.commit()
