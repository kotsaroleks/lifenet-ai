from __future__ import annotations

import logging
import os

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings
from app.models_db import Base


logger = logging.getLogger(__name__)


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
    # create_all skips indexes on tables that already exist.
    try:
        async with engine.begin() as conn:
            await conn.execute(text(
                "CREATE UNIQUE INDEX IF NOT EXISTS ux_decisions_point ON decisions (session_id, decision_point)"
            ))
    except IntegrityError:
        logger.warning("duplicate decisions from before this index exist; uniqueness is not enforced by the db")


async def get_session() -> AsyncSession:
    async with async_session_factory() as session:
        yield session
