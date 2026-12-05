import os

from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

# ---------------------------------------------------------
# Database configuration
# ---------------------------------------------------------
# If DATABASE_URL exists in .env, MITRA will use it.
# Otherwise, local development automatically uses SQLite.
#
# Local default:
# sqlite+aiosqlite:///./mitra.db
#
# Production example:
# postgresql+asyncpg://user:password@localhost/mitra_bmsit
# ---------------------------------------------------------

APP_ENV = os.getenv("APP_ENV", "development").lower()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    if APP_ENV == "production":
        raise RuntimeError(
            "DATABASE_URL must be configured in production."
        )

    DATABASE_URL = "sqlite+aiosqlite:///./mitra.db"

if APP_ENV == "production" and DATABASE_URL.startswith("sqlite"):
    raise RuntimeError(
        "SQLite is not permitted in production."
    )

engine_kwargs = {
    "echo": False,
}

# pool_pre_ping is useful for server databases such as PostgreSQL,
# but is unnecessary for our local SQLite database.
if not DATABASE_URL.startswith("sqlite"):
    engine_kwargs["pool_pre_ping"] = True

engine = create_async_engine(
    DATABASE_URL,
    **engine_kwargs,
)

AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

Base = declarative_base()


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session