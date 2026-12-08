from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

_url = settings.database_url
for _p in ("postgres://", "postgresql://"):  # Neon/Supabase give these; we use the psycopg3 driver
    if _url.startswith(_p):
        _url = "postgresql+psycopg://" + _url[len(_p):]
_args = {"check_same_thread": False} if _url.startswith("sqlite") else {}
engine = create_engine(_url, pool_pre_ping=True, connect_args=_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
