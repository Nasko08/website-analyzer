from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import analyze, auth, health, history
from app.core.config import get_settings
from app.core.constants import API_V1_PREFIX
from app.core.logging import configure_logging
from app.db.base import Base
from app.db.models import Analysis, User  # noqa: F401 — ensure models are registered
from app.db.session import engine
from app.middleware.rate_limit import RateLimitMiddleware

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    configure_logging(debug=settings.DEBUG)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="Analyze any company website and receive AI-powered insights.",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Rate limiting
    app.add_middleware(RateLimitMiddleware)

    # Routers
    app.include_router(health.router)
    app.include_router(auth.router, prefix=API_V1_PREFIX)
    app.include_router(analyze.router, prefix=API_V1_PREFIX)
    app.include_router(history.router, prefix=API_V1_PREFIX)

    return app


app = create_app()
