"""Database engine and session factory with safe URL normalization and serverless pooling."""
import logging
import os
from urllib.parse import urlparse

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import get_settings

logger = logging.getLogger("jarvis.db")


def normalize_database_url(raw_url: str) -> str:
    """Normalize common Postgres URL variations without logging credentials."""
    url = (raw_url or "").strip().strip('"').strip("'")
    if url.startswith("DATABASE_URL="):
        url = url[len("DATABASE_URL="):].strip()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg2://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://"):]
    return url


settings = get_settings()
raw_db_url = normalize_database_url(settings.DATABASE_URL)

if settings.is_production and raw_db_url.startswith("sqlite"):
    logger.warning(
        "Running production with SQLite (%s). Data on serverless /tmp is ephemeral. "
        "Set DATABASE_URL to Supabase PostgreSQL for persistent multi-container storage.",
        "memory" if ":memory:" in raw_db_url else "sqlite-file",
    )

connect_args = {}
engine_kwargs = {"pool_pre_ping": True, "future": True}

if raw_db_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
elif os.environ.get("VERCEL"):
    # Serverless lambdas should avoid holding idle pooler connections across freezes.
    engine_kwargs["poolclass"] = NullPool
    connect_args = {"connect_timeout": 10}
else:
    connect_args = {"connect_timeout": 10}

engine = create_engine(
    raw_db_url,
    connect_args=connect_args,
    **engine_kwargs,
)

if raw_db_url.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


def get_db():
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_status() -> dict:
    """Safely check DB connectivity without exposing URLs or credentials."""
    parsed = urlparse(raw_db_url)
    dialect = parsed.scheme.split("+")[0] if parsed.scheme else "unknown"
    is_persistent = dialect == "postgresql" or (
        dialect == "sqlite" and "/tmp/" not in raw_db_url and ":memory:" not in raw_db_url
    )
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {
            "status": "ok",
            "dialect": dialect,
            "persistent": is_persistent,
        }
    except Exception as exc:
        logger.error("Database health check failed (%s): %s", dialect, exc.__class__.__name__)
        return {
            "status": "error",
            "dialect": dialect,
            "persistent": is_persistent,
            "error_type": exc.__class__.__name__,
        }
