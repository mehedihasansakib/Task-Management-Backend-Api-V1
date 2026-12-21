
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
)

from app.core.config import settings
from sqlalchemy.engine import make_url

database_url = make_url(settings.DATABASE_URL)

# Remove PostgreSQL connection parameters that asyncpg
# does not support.
query_params = dict(database_url.query)
query_params.pop("sslmode", None)
query_params.pop("channel_binding", None)

database_url = database_url.set(
    drivername="postgresql+asyncpg",
    query=query_params,
)

engine = create_async_engine(
    database_url,
    echo=False,
    pool_pre_ping=True,
    connect_args={"ssl": "require"},
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
)



async def get_db():
    async with AsyncSessionLocal() as session:
        yield session