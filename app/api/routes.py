"""Versioned HTTP routes."""
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.core.config import get_settings
from app.core.database import check_database
from app.repositories.menu import MenuRepository
from app.api.dependencies import get_menu_repository
from app.schemas.common import HealthResponse, PaginatedResponse
from app.schemas.menu import MenuItemCreate, MenuItemResponse, MenuItemUpdate

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["System"])
def health() -> HealthResponse:
    settings = get_settings()
    database = check_database()
    return HealthResponse(
        status="ok" if database["status"] == "connected" else "degraded",
        application=settings.app_name,
        environment=settings.app_env,
        database=database,
    )


@router.get("/menu", response_model=PaginatedResponse, tags=["Menu"])
def list_menu(
    q: str | None = Query(default=None, min_length=1, max_length=80),
    category: str | None = Query(default=None, min_length=2, max_length=80),
    available_only: bool = False,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    repo: MenuRepository = Depends(get_menu_repository),
):
    items, total = repo.list(offset=offset, limit=limit, query=q, category=category,
                             available_only=available_only)
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get("/menu/{item_id}", response_model=MenuItemResponse, tags=["Menu"])
def get_menu_item(item_id: str, repo: MenuRepository = Depends(get_menu_repository)):
    item = repo.get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Menu item not found")
    return item


@router.post("/menu", response_model=MenuItemResponse, status_code=status.HTTP_201_CREATED, tags=["Menu"])
def create_menu_item(payload: MenuItemCreate, repo: MenuRepository = Depends(get_menu_repository)):
    try:
        return repo.create(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.patch("/menu/{item_id}", response_model=MenuItemResponse, tags=["Menu"])
def update_menu_item(item_id: str, payload: MenuItemUpdate,
                     repo: MenuRepository = Depends(get_menu_repository)):
    updated = repo.update(item_id, payload.model_dump(exclude_unset=True))
    if updated is None:
        raise HTTPException(status_code=404, detail="Menu item not found")
    return updated


@router.delete("/menu/{item_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Menu"])
def delete_menu_item(item_id: str, repo: MenuRepository = Depends(get_menu_repository)):
    if not repo.delete(item_id):
        raise HTTPException(status_code=404, detail="Menu item not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
