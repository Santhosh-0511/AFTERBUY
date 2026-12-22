from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError
from app.users.models import AuditLog, User, UserPreference
from app.users.schemas import UserPreferenceUpdateRequest, UserUpdateRequest


async def get_user_with_preferences(db: AsyncSession, user_id) -> User:
    result = await db.execute(
        select(User).options(selectinload(User.preferences)).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User not found")
    return user


async def update_user_profile(db: AsyncSession, user: User, payload: UserUpdateRequest) -> User:
    if payload.display_name is not None:
        user.display_name = payload.display_name.strip()
    if payload.timezone is not None:
        user.timezone = payload.timezone.strip()
    if payload.preferred_currency is not None:
        user.preferred_currency = payload.preferred_currency.upper()

    db.add(
        AuditLog(
            user_id=user.id,
            action="user.profile_updated",
            entity_type="user",
            entity_id=str(user.id),
        )
    )
    await db.commit()
    return await get_user_with_preferences(db, user.id)


async def update_user_preferences(
    db: AsyncSession, user: User, payload: UserPreferenceUpdateRequest
) -> UserPreference:
    result = await db.execute(select(UserPreference).where(UserPreference.user_id == user.id))
    prefs = result.scalar_one_or_none()
    if not prefs:
        prefs = UserPreference(user_id=user.id)
        db.add(prefs)

    if payload.notification_preferences is not None:
        prefs.notification_preferences = {
            **prefs.notification_preferences,
            **payload.notification_preferences,
        }
    if payload.reminder_preferences is not None:
        prefs.reminder_preferences = {
            **prefs.reminder_preferences,
            **payload.reminder_preferences,
        }
    if payload.privacy_preferences is not None:
        prefs.privacy_preferences = {
            **prefs.privacy_preferences,
            **payload.privacy_preferences,
        }

    db.add(
        AuditLog(
            user_id=user.id,
            action="user.preferences_updated",
            entity_type="user_preference",
            entity_id=str(user.id),
        )
    )
    await db.commit()
    await db.refresh(prefs)
    return prefs


async def export_user_data(db: AsyncSession, user: User) -> dict:
    full_user = await get_user_with_preferences(db, user.id)
    audit_result = await db.execute(
        select(AuditLog)
        .where(AuditLog.user_id == user.id)
        .order_by(AuditLog.created_at.desc())
        .limit(200)
    )
    logs = audit_result.scalars().all()
    return {
        "user": {
            "id": str(full_user.id),
            "email": full_user.email,
            "display_name": full_user.display_name,
            "timezone": full_user.timezone,
            "preferred_currency": full_user.preferred_currency,
            "created_at": full_user.created_at.isoformat(),
        },
        "preferences": (
            {
                "notification_preferences": full_user.preferences.notification_preferences,
                "reminder_preferences": full_user.preferences.reminder_preferences,
                "privacy_preferences": full_user.preferences.privacy_preferences,
            }
            if full_user.preferences
            else None
        ),
        "recent_audit_logs": [
            {
                "action": log.action,
                "entity_type": log.entity_type,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ],
    }


async def delete_user_account(db: AsyncSession, user: User) -> None:
    await db.delete(user)
    await db.commit()
