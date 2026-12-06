"""MongoDB persistence operations for menu items."""
from datetime import datetime, timezone

from pymongo import ASCENDING, ReturnDocument
from pymongo.collection import Collection
from pymongo.errors import DuplicateKeyError


class MenuRepository:
    def __init__(self, collection: Collection):
        self.collection = collection

    def ensure_indexes(self) -> None:
        self.collection.create_index([("name", ASCENDING)])
        self.collection.create_index([("category", ASCENDING), ("is_available", ASCENDING)])
        self.collection.create_index([("branch_ids", ASCENDING)])
        self.collection.create_index("item_id", unique=True)

    def list(self, *, offset: int = 0, limit: int = 20, query: str | None = None,
             category: str | None = None, available_only: bool = False) -> tuple[list[dict], int]:
        filters: dict = {}
        if query:
            filters["$or"] = [
                {"name": {"$regex": query, "$options": "i"}},
                {"description": {"$regex": query, "$options": "i"}},
                {"tags": {"$regex": query, "$options": "i"}},
            ]
        if category:
            filters["category"] = {"$regex": f"^{category}$", "$options": "i"}
        if available_only:
            filters["is_available"] = True
        total = self.collection.count_documents(filters)
        cursor = self.collection.find(filters, {"_id": 0}).sort("name", ASCENDING).skip(offset).limit(limit)
        return list(cursor), total

    def get(self, item_id: str) -> dict | None:
        return self.collection.find_one({"item_id": item_id}, {"_id": 0})

    def create(self, payload: dict) -> dict:
        now = datetime.now(timezone.utc)
        document = {**payload, "created_at": now, "updated_at": now}
        try:
            self.collection.insert_one(document)
        except DuplicateKeyError as exc:
            raise ValueError("A menu item with this item_id already exists") from exc
        document.pop("_id", None)
        return document

    def update(self, item_id: str, changes: dict) -> dict | None:
        changes = {key: value for key, value in changes.items() if value is not None}
        if not changes:
            return self.get(item_id)
        changes["updated_at"] = datetime.now(timezone.utc)
        return self.collection.find_one_and_update(
            {"item_id": item_id},
            {"$set": changes},
            projection={"_id": 0},
            return_document=ReturnDocument.AFTER,
        )

    def delete(self, item_id: str) -> bool:
        return self.collection.delete_one({"item_id": item_id}).deleted_count == 1
