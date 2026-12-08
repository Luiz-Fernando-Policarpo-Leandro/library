from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.database.base import Base, engine
from app.database.schema import migrate_legacy_schema
from app.database.sql_migrations import (
    mark_schema_compatibility_complete,
    run_sql_migrations,
)
from app.database.seed import seed_admin
from app.core.security import AUTH_ALLOWED_ORIGINS
from app.routers import auth_router, book_router, favorite_router, user_router
from app.services.image_storage import UPLOAD_DIR


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    if run_sql_migrations(engine):
        migrate_legacy_schema(engine)
        Base.metadata.create_all(bind=engine)
        mark_schema_compatibility_complete(engine)
        run_sql_migrations(engine)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    seed_admin()
    yield


app = FastAPI(
    title="Plataforma de Publicacao de Livros",
    version="1.0.0",
    telemetry={"tracing": False, "metrics": False, "logs": False, "operation_spans": False},
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(AUTH_ALLOWED_ORIGINS),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


app.include_router(auth_router.router)
app.include_router(user_router.router)
app.include_router(user_router.users_router)
app.include_router(book_router.router)
app.include_router(favorite_router.router)
app.mount("/media", StaticFiles(directory=str(UPLOAD_DIR), check_dir=False), name="media")