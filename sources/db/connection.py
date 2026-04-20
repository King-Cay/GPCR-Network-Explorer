"""SQLite database connection and session management"""

import os
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from sources.db.models import Base
from utils import get_logger

logger = get_logger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///data/biomed.db")


def get_engine():
    """Create and return SQLAlchemy engine."""
    engine = create_engine(
        DATABASE_URL,
        echo=False,
        poolclass=StaticPool if "sqlite" in DATABASE_URL else None,
        connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
    )
    
    return engine


def init_db():
    """Initialize database schema."""
    engine = get_engine()
    logger.info(f"Initializing database: {DATABASE_URL}")
    Base.metadata.create_all(bind=engine)
    logger.info("Database schema created")
    return engine


def get_session() -> Session:
    """Get new database session."""
    engine = get_engine()
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return SessionLocal()


def enable_foreign_keys(db_api_conn, connection_record):
    """Enable foreign key constraints for SQLite."""
    if "sqlite" in DATABASE_URL:
        cursor = db_api_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def setup_sqlite_pragmas():
    """Setup SQLite performance pragmas."""
    engine = get_engine()
    
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_conn, connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.execute("PRAGMA cache_size=-64000")
        cursor.close()
    
    return engine
