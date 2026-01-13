from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import AsyncSession
from functools import lru_cache
from constants import DB_URL

@lru_cache
def get_engine():
    return create_async_engine(
        DB_URL,echo =False
    )
    
AsyncSessionLocal = sessionmaker(
    autocommit = False,
    autoflush=False,
    bind = get_engine(),
    class_=AsyncSession
)


async def get_db_session():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except:
            await session.rollback()
            raise
            
            