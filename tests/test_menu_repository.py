from datetime import datetime, timezone

import mongomock
import pytest

from app.repositories.menu import MenuRepository


@pytest.fixture
def repository():
    db = mongomock.MongoClient().db
    repo = MenuRepository(db["menu_items"])
    repo.ensure_indexes()
    return repo


def sample_item(item_id="DISH-001"):
    return {
        "item_id": item_id,
        "name": "Chicken Biryani",
        "description": "Aromatic rice with chicken",
        "category": "Pakistani",
        "price_pkr": 450.0,
        "is_available": True,
        "tags": ["rice", "spicy"],
        "allergens": [],
        "branch_ids": ["KHI-01"],
    }


def test_create_and_get(repository):
    created = repository.create(sample_item())
    assert created["item_id"] == "DISH-001"
    assert isinstance(created["created_at"], datetime)
    assert repository.get("DISH-001")["name"] == "Chicken Biryani"


def test_duplicate_item_id_is_rejected(repository):
    repository.create(sample_item())
    with pytest.raises(ValueError, match="already exists"):
        repository.create(sample_item())


def test_list_filters_and_paginates(repository):
    repository.create(sample_item())
    repository.create({**sample_item("DISH-002"), "name": "Beef Karahi", "category": "BBQ"})
    items, total = repository.list(category="Pakistani", available_only=True, offset=0, limit=10)
    assert total == 1
    assert items[0]["item_id"] == "DISH-001"


def test_update_and_delete(repository):
    repository.create(sample_item())
    updated = repository.update("DISH-001", {"price_pkr": 500})
    assert updated["price_pkr"] == 500
    assert repository.delete("DISH-001") is True
    assert repository.get("DISH-001") is None
