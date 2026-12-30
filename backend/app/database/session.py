"""Database engine and session configuration (PostgreSQL/Supabase with SQLite fallback)."""
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.utils.config import IS_VERCEL, get_settings


class Base(DeclarativeBase):
    pass


def _build_engine():
    settings = get_settings()
    url = settings.normalized_database_url
    connect_args = {}
    engine_kwargs = {"pool_pre_ping": True, "pool_recycle": 300}

    if url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
        engine_kwargs = {}
    elif IS_VERCEL:
        # Serverless functions should avoid holding idle pooled connections
        engine_kwargs = {"poolclass": NullPool, "pool_pre_ping": True}

    engine = create_engine(url, connect_args=connect_args, **engine_kwargs)

    if url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
