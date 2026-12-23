from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.router import api_router
from app.config.settings import get_settings
from app.core.database import engine
from app.core.logging import configure_logging
from app.core.redis import check_redis_health, close_redis


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    if settings.APP_ENV == "production" and settings.SECRET_KEY in {
        "dev-insecure-secret-key-change-in-production",
        "replace-with-a-secure-random-64-char-hex-string",
    }:
        raise RuntimeError("Insecure SECRET_KEY configured for production")
    configure_logging(debug=settings.DEBUG)
    yield
    await close_redis()
    await engine.dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version="0.1.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)

    @app.get("/health", tags=["health"])
    @app.get("/api/v1/health", tags=["health"])
    async def health():
        db_ok = False
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
                db_ok = True
        except Exception:
            db_ok = False

        redis_ok = await check_redis_health()
        return {
            "status": "ok" if (db_ok or settings.APP_ENV == "test") else "degraded",
            "database": "up" if db_ok else "down",
            "redis": "up" if redis_ok else "down",
        }

    return app


app = create_app()
