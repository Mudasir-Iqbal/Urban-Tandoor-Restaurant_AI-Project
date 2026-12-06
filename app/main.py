"""Urban Tandoor API entry point."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.api.knowledge import router as knowledge_router
from app.api.chat import router as chat_router
from app.core.config import get_settings
from app.core.database import close_database, get_database
from app.core.errors import register_error_handlers
from app.repositories.menu import MenuRepository


@asynccontextmanager
async def lifespan(application: FastAPI):
    # Resolve the dependency override as well, so tests can use an isolated database.
    database_provider = application.dependency_overrides.get(get_database, get_database)
    try:
        MenuRepository(database_provider()["menu_items"]).ensure_indexes()
    except Exception:
        # Keep the API process available; /health reports database status explicitly.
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
    register_error_handlers(application)
    application.include_router(router, prefix=settings.api_prefix)
    application.include_router(knowledge_router, prefix=settings.api_prefix)
    application.include_router(chat_router, prefix=settings.api_prefix)
    return application


app = create_app()
