from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.auth.schemas import (
    ForgotPasswordRequest,
    GoogleCallbackRequest,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
)
from app.auth.service import (
    login_user,
    login_with_google_code,
    logout_user,
    refresh_access_token,
    register_user,
    request_password_reset_otp,
    reset_password_with_otp,
)
from app.config.settings import get_settings
from app.core.database import get_db
from app.users.models import User
from app.users.schemas import UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


def _client_meta(request: Request) -> tuple[str | None, str | None]:
    ua = request.headers.get("user-agent")
    ip = request.client.host if request.client else None
    return (ua[:255] if ua else None, ip)


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    ua, ip = _client_meta(request)
    return await register_user(db, payload, user_agent=ua, ip_address=ip)


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    ua, ip = _client_meta(request)
    return await login_user(db, payload, user_agent=ua, ip_address=ip)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    payload: RefreshRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    ua, ip = _client_meta(request)
    return await refresh_access_token(db, payload.refresh_token, user_agent=ua, ip_address=ip)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    payload: LogoutRequest,
    db: AsyncSession = Depends(get_db),
):
    await logout_user(db, payload.refresh_token)


@router.get("/me", response_model=UserOut)
async def me(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/google/login")
async def google_login_url():
    settings = get_settings()
    if not settings.GOOGLE_CLIENT_ID:
        return {"enabled": False, "auth_url": None}
    params = urlencode(
        {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "response_type": "code",
            "scope": "openid email profile",
            "access_type": "offline",
            "prompt": "select_account",
        }
    )
    return {
        "enabled": True,
        "auth_url": f"https://accounts.google.com/o/oauth2/v2/auth?{params}",
    }


@router.post("/google/callback", response_model=TokenResponse)
async def google_callback(
    payload: GoogleCallbackRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    ua, ip = _client_meta(request)
    return await login_with_google_code(db, payload.code, user_agent=ua, ip_address=ip)


@router.post("/forgot-password")
async def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    _, ip = _client_meta(request)
    return await request_password_reset_otp(db, payload.email, ip_address=ip)


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT)
async def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    _, ip = _client_meta(request)
    await reset_password_with_otp(
        db, payload.email, payload.otp, payload.new_password, ip_address=ip
    )
