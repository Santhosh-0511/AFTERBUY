from fastapi import APIRouter

from app.agents.router import router as agents_router
from app.analytics.router import router as analytics_router
from app.auth.router import router as auth_router
from app.documents.router import router as documents_router
from app.maintenance.router import router as maintenance_router
from app.notifications.router import router as notifications_router
from app.policies.router import router as policies_router
from app.purchases.router import router as purchases_router
from app.recalls.router import router as recalls_router
from app.refunds.router import router as refunds_router
from app.users.router import router as users_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(purchases_router)
api_router.include_router(documents_router)
api_router.include_router(policies_router)
api_router.include_router(refunds_router)
api_router.include_router(notifications_router)
api_router.include_router(analytics_router)
api_router.include_router(agents_router)
api_router.include_router(maintenance_router)
api_router.include_router(recalls_router)
