from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


def connection_options(url):
    # Driver connect_args override URL options; preserve trusted deployment/test
    # search_path before imposing the application's final statement deadline.
    configured = make_url(url).query.get("options", "")
    if not isinstance(configured, str):
        raise ValueError("Database options must have one explicit value")
    return (configured + " -c statement_timeout=10000").strip()


engine = create_engine(
    get_settings().database_url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    connect_args={"options": connection_options(get_settings().database_url)},
)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def get_session():
    with SessionLocal() as session:
        yield session
