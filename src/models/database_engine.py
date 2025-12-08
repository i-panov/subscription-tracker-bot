"""
Инициализация SQLAlchemy движка и сессий
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from typing import Generator
from contextlib import contextmanager
from src.config import Config

# Создание движка для SQLite
engine = create_engine(
    f"sqlite:///{Config.DATABASE_PATH}",
    poolclass=StaticPool,
    connect_args={"check_same_thread": False},
    echo=False,
    future=True
)

# Создание фабрики сессий
SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False
)

def init_database():
    """Инициализация базы данных (создание таблиц)"""
    from src.models.sqlalchemy_models import Base
    Base.metadata.create_all(bind=engine)

def get_db() -> Session:
    """Получение сессии базы данных"""
    db = SessionLocal()
    try:
        return db
    except Exception:
        db.close()
        raise

@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """Контекстный менеджер для работы с базой данных"""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
