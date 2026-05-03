from collections.abc import AsyncGenerator

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.settings import settings

engine = create_async_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


@event.listens_for(engine.sync_engine, "connect")
def _register_pgvector(dbapi_connection, _connection_record) -> None:
    """Enable pgvector codec for asyncpg connections used by SQLAlchemy."""
    if "asyncpg" not in settings.database_url:
        return
    import asyncio

    from pgvector.asyncpg import register_vector

    asyncio.run(register_vector(dbapi_connection))


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with SessionLocal() as session:
        yield session
 
