import os

import ssl
from sqlalchemy.engine import make_url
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

engine_kwargs = {
    "echo": False,
}

database_url = make_url(DATABASE_URL)
if APP_ENV == "production" and database_url.get_backend_name() != "postgresql":
    raise RuntimeError(
        "Production requires a PostgreSQL database."
    )

if database_url.drivername in (
    "postgres",
    "postgresql",
    "postgresql+asyncpg",
):
    database_url = database_url.set(
        drivername="postgresql+asyncpg"
    )

    if database_url.host and database_url.host.endswith(".neon.tech"):
        database_url = database_url.difference_update_query(
            ["sslmode", "channel_binding"]
        )

        engine_kwargs["connect_args"] = {
            "ssl": ssl.create_default_context()
        }

    engine_kwargs["pool_pre_ping"] = True

engine = create_async_engine(
    database_url,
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