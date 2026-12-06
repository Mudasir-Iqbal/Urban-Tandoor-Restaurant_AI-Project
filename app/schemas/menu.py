"""Menu item input/output contracts."""
from datetime import datetime
from typing import Any

from pydantic import Field, field_validator

from app.schemas.common import APIModel


class MenuItemCreate(APIModel):
    item_id: str = Field(min_length=2, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=1000)
    category: str = Field(min_length=2, max_length=80)
    price_pkr: float = Field(gt=0, le=1_000_000)
    is_available: bool = True
    tags: list[str] = Field(default_factory=list, max_length=20)
    allergens: list[str] = Field(default_factory=list, max_length=30)
    branch_ids: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("name", "category")
    @classmethod
    def strip_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be blank")
        return value


class MenuItemUpdate(APIModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    category: str | None = Field(default=None, min_length=2, max_length=80)
    price_pkr: float | None = Field(default=None, gt=0, le=1_000_000)
    is_available: bool | None = None
    tags: list[str] | None = Field(default=None, max_length=20)
    allergens: list[str] | None = Field(default=None, max_length=30)
    branch_ids: list[str] | None = Field(default=None, max_length=20)


class MenuItemResponse(APIModel):
    item_id: str
    name: str
    description: str
    category: str
    price_pkr: float
    is_available: bool
    tags: list[str]
    allergens: list[str]
    branch_ids: list[str]
    created_at: datetime | None = None
    updated_at: datetime | None = None
