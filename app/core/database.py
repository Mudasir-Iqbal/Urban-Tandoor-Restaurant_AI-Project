"""MongoDB client management.

The client is created lazily, shared across requests, and closed at application shutdown.
Importing the application never requires a live database connection.
"""
from functools import lru_cache

from pymongo import MongoClient
from pymongo.database import Database

from app.core.config import get_settings


class DatabaseUnavailable(RuntimeError):
    """Raised when MongoDB cannot be reached."""


@lru_cache(maxsize=1)
def get_client() -> MongoClient:
    settings = get_settings()
    return MongoClient(
        settings.mongodb_uri,
        appname="urban-tandoor-platform",
        serverSelectionTimeoutMS=settings.mongodb_server_selection_timeout_ms,
        connectTimeoutMS=settings.mongodb_server_selection_timeout_ms,
        retryWrites=True,
    )


def get_database() -> Database:
    return get_client()[get_settings().mongodb_database]


def close_database() -> None:
    if get_client.cache_info().currsize:
        get_client().close()
        get_client.cache_clear()


def check_database() -> dict:
    try:
        database = get_database()
        database.command("ping")
        return {"status": "connected", "database": database.name}
    except Exception as exc:
        return {"status": "unavailable", "error": type(exc).__name__}
