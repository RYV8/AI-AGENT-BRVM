from __future__ import annotations

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import Settings, get_settings

_ENGINE = None
_SESSION_FACTORY = None


def get_engine(settings: Settings | None = None):
    global _ENGINE
    if _ENGINE is None:
        current = settings or get_settings()
        _ENGINE = create_async_engine(
            current.database_url,
            pool_pre_ping=True,
            future=True,
            echo=current.app_env == "development",
        )
    return _ENGINE


def get_session_factory(settings: Settings | None = None):
    global _SESSION_FACTORY
    if _SESSION_FACTORY is None:
        _SESSION_FACTORY = async_sessionmaker(
            get_engine(settings),
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return _SESSION_FACTORY


async def get_db_session() -> AsyncIterator[AsyncSession]:
    session_factory = get_session_factory()
    async with session_factory() as session:
        yield session
