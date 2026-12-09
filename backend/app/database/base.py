
import os

from sqlalchemy import create_engine, event
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool


DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    DATABASE_URL = URL.create(
        "postgresql+psycopg",
        username=os.getenv("POSTGRES_USER", "library"),
        password=os.getenv("POSTGRES_PASSWORD", "library-dev-password"),
        host="db",
        port=5432,
        database=os.getenv("POSTGRES_DB", "library"),
    ).render_as_string(hide_password=False)

database_url = make_url(DATABASE_URL)
if database_url.get_backend_name() == "sqlite":
    sqlite_options = {"connect_args": {"check_same_thread": False}}
    if database_url.database in (None, "", ":memory:"):
        engine = create_engine(
            DATABASE_URL,
            poolclass=StaticPool,
            **sqlite_options,
        )
    else:
        engine = create_engine(DATABASE_URL, **sqlite_options)

    @event.listens_for(engine, "connect")
    def enable_sqlite_foreign_keys(connection, _record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
elif database_url.get_backend_name() == "postgresql":
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
    )
else:
    raise RuntimeError("DATABASE_URL deve apontar para SQLite ou PostgreSQL.")

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
