"""
SQLAlchemy database setup — SQLite for local dev, swap URL for Postgres in prod.

The DATABASE_URL is read from the environment (see app/config.py):
    export DATABASE_URL="postgresql://user:pass@host/db"
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from app.config import settings

# SQLite needs check_same_thread=False; Postgres doesn't. Detect by scheme.
_connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

engine = create_engine(settings.database_url, connect_args=_connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()