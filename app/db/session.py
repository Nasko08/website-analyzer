from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

settings = get_settings()

_raw_url = settings.DATABASE_URL
_is_sqlite = _raw_url.startswith("sqlite")

# Convert sync postgresql:// URL to async postgresql+asyncpg://
if not _is_sqlite:
    _db_url = _raw_url.replace(
        "postgresql://", "postgresql+asyncpg://", 1
    ).replace(
        "postgres://", "postgresql+asyncpg://", 1
    )
else:
    _db_url = _raw_url

# SQLite doesn't support pool_size/max_overflow
_engine_kwargs: dict = {"echo": settings.DEBUG}
if not _is_sqlite:
    _engine_kwargs.update({"pool_pre_ping": True, "pool_size": 10, "max_overflow": 20})
else:
    # Required for SQLite to work safely across async tasks
    _engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_async_engine(_db_url, **_engine_kwargs)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield an async DB session, closing it when done."""
    async with AsyncSessionLocal() as session:
        yield session
