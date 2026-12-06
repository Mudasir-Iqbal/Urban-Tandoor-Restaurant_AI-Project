"""FastAPI dependencies."""
from fastapi import Depends
from pymongo.database import Database

from app.core.database import get_database
from app.repositories.menu import MenuRepository


def get_menu_repository(db: Database = Depends(get_database)) -> MenuRepository:
    return MenuRepository(db["menu_items"])
