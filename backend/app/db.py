"""
SQLAlchemy engine + session factory.

Works unmodified against:
  - SQLite   (zero-setup local dev, the default)
  - Postgres (Render / Railway / Supabase / any standard connection string)

Swapping databases is a single environment variable change (DATABASE_URL) -
no code changes required.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.core.config import settings

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    # Needed because FastAPI can use the connection across threads.
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency: yields a DB session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
