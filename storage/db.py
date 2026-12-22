"""Database engine and session helpers (lazy initialization)."""

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from config import get_settings
from storage.models import Base


def _engine():
    """Create engine from settings; avoid eager I/O at import time."""
    return create_engine(get_settings().database_url, pool_pre_ping=True)


_engine_cache = None


def get_engine():
    global _engine_cache
    if _engine_cache is None:
        _engine_cache = _engine()
    return _engine_cache


def get_session_factory():
    """Return a sessionmaker bound to the engine."""
    return sessionmaker(bind=get_engine(), expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a DB session."""
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()


def init_db() -> None:
    """Create all tables (dev/test only; production uses Alembic)."""
    Base.metadata.create_all(bind=get_engine())


def ping() -> bool:
    """Check DB connectivity."""
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False