from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.core.database import get_db
from app.users.models import User
from app.users.schemas import (
    UserOut,
    UserPreferenceOut,
    UserPreferenceUpdateRequest,
    UserUpdateRequest,
)
from app.users.service import (
    delete_user_account,
    export_user_data,
    update_user_preferences,
    update_user_profile,
)

router = APIRouter(prefix="/users", tags=["users"])


@router.patch("/me", response_model=UserOut)
async def patch_me(
    payload: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await update_user_profile(db, current_user, payload)


@router.patch("/me/preferences", response_model=UserPreferenceOut)
async def patch_my_preferences(
    payload: UserPreferenceUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await update_user_preferences(db, current_user, payload)


@router.get("/me/export")
async def get_my_data_export(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await export_user_data(db, current_user)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_me(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await delete_user_account(db, current_user)
