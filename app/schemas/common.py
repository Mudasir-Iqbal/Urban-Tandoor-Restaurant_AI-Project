"""Shared API response contracts."""
from pydantic import BaseModel, ConfigDict


class APIModel(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class HealthResponse(APIModel):
    status: str
    application: str
    environment: str
    database: dict


class PaginatedResponse(APIModel):
    items: list[dict]
    total: int
    limit: int
    offset: int
