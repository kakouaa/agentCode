from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Generator
from urllib.parse import quote_plus

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker


def _load_env_files() -> None:
    try:
        from dotenv import load_dotenv
    except Exception:
        return

    project_root = Path(__file__).resolve().parents[2]
    backend_root = Path(__file__).resolve().parents[1]
    load_dotenv(project_root / ".env", override=False)
    load_dotenv(backend_root / ".env", override=False)


_load_env_files()


def _build_mysql_url_from_env() -> str:
    host = os.getenv("MYSQL_HOST")
    port = os.getenv("MYSQL_PORT", "3306")
    user = os.getenv("MYSQL_USER")
    password = os.getenv("MYSQL_PASSWORD")
    database = os.getenv("MYSQL_DATABASE")
    if not host or not user or password is None or not database:
        return ""

    user_q = quote_plus(user)
    pwd_q = quote_plus(password)
    db_q = quote_plus(database)
    return f"mysql+pymysql://{user_q}:{pwd_q}@{host}:{port}/{db_q}?charset=utf8mb4"


def _resolve_database_url() -> str:
    if DATABASE_URL:
        return DATABASE_URL

    mysql_url = MYSQL_URL
    if mysql_url:
        return mysql_url

    raise RuntimeError(
        "MySQL database configuration is required. Set DATABASE_URL or "
        "MYSQL_HOST/MYSQL_PORT/MYSQL_USER/MYSQL_PASSWORD/MYSQL_DATABASE."
    )


_engine_kwargs: Dict[str, Any] = {
    "future": True,
    "pool_pre_ping": True,
}

Base = declarative_base()
DATABASE_URL = os.getenv("DATABASE_URL", "")
MYSQL_URL = _build_mysql_url_from_env()


@lru_cache(maxsize=1)
def get_database_url() -> str:
    return _resolve_database_url()


@lru_cache(maxsize=1)
def get_engine():
    return create_engine(get_database_url(), **_engine_kwargs)


@lru_cache(maxsize=1)
def get_session_factory():
    return sessionmaker(
        bind=get_engine(),
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
        class_=Session,
    )


def SessionLocal() -> Session:
    return get_session_factory()()


def init_db() -> None:
    # Import models here to avoid circular imports.
    from . import models  # noqa: F401

    Base.metadata.create_all(bind=get_engine())


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
