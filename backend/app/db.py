from __future__ import annotations

import os

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings
from app.models_db import Base


def _sqlite_url(db_path: str) -> str:
    directory = os.path.dirname(db_path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    return f"sqlite+aiosqlite:///{db_path}"


engine = create_async_engine(_sqlite_url(settings.db_path), echo=False)
async_session_factory = async_sessionmaker(engine, expire_on_commit=False)


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Streams live in memory, so nothing is still running after a restart.
        await conn.execute(text("UPDATE runs SET status = 'stopped' WHERE status = 'running'"))


async def get_session() -> AsyncSession:
    async with async_session_factory() as session:
        yield session
