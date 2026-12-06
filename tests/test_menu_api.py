from fastapi.testclient import TestClient
import mongomock
import pytest

from app.core.database import get_database
from app.main import create_app


@pytest.fixture
def client():
    database = mongomock.MongoClient().urban_tandoor_test
    application = create_app()
    application.dependency_overrides[get_database] = lambda: database
    with TestClient(application) as test_client:
        yield test_client
    application.dependency_overrides.clear()


def payload(item_id="DISH-API-001"):
    return {
        "item_id": item_id,
        "name": "Chicken Biryani",
        "description": "Aromatic rice with chicken",
        "category": "Pakistani",
        "price_pkr": 450,
        "is_available": True,
        "tags": ["rice", "spicy"],
        "allergens": [],
        "branch_ids": ["KHI-01"],
    }


def test_create_read_and_list_menu(client):
    created = client.post("/api/v1/menu", json=payload())
    assert created.status_code == 201
    assert created.json()["item_id"] == "DISH-API-001"

    fetched = client.get("/api/v1/menu/DISH-API-001")
    assert fetched.status_code == 200
    assert fetched.json()["price_pkr"] == 450

    listed = client.get("/api/v1/menu", params={"q": "biryani", "limit": 10})
    assert listed.status_code == 200
    assert listed.json()["total"] == 1


def test_invalid_price_is_rejected(client):
    response = client.post("/api/v1/menu", json={**payload(), "price_pkr": -10})
    assert response.status_code == 422


def test_missing_menu_item_returns_404(client):
    response = client.get("/api/v1/menu/DOES-NOT-EXIST")
    assert response.status_code == 404
