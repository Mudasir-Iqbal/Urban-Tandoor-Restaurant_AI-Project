"""Urban Tandoor API entry point."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.config import get_settings
from app.core.database import close_database, get_database
from app.repositories.menu import MenuRepository


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Do not make a network connection during import. Index creation is best-effort;
    # health endpoint reports database availability without preventing API startup.
    try:
        MenuRepository(get_database()["menu_items"]).ensure_indexes()
    except Exception:
        pass
    yield
    close_database()


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Restaurant operations API. AI services are optional and isolated from core CRUD.",
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )
    application.include_router(router, prefix=settings.api_prefix)
    return application


app = create_app()
