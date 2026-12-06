from app.services.restaurant_chat import cart_details, normalize_cart


def sample_menu():
    return {
        "BIRYANI": {
            "item_id": "BIRYANI", "name": "Chicken Biryani",
            "price_pkr": 450, "is_available": True,
        },
        "RAITA": {
            "item_id": "RAITA", "name": "Raita",
            "price_pkr": 80, "is_available": True,
        },
        "SOLD": {
            "item_id": "SOLD", "name": "Unavailable Dish",
            "price_pkr": 100, "is_available": False,
        },
    }


def test_normalize_cart_rejects_unknown_unavailable_and_invalid_quantities():
    menu = sample_menu()
    result = normalize_cart([
        {"item_id": "BIRYANI", "quantity": 2},
        {"item_id": "SOLD", "quantity": 1},
        {"item_id": "UNKNOWN", "quantity": 1},
        {"item_id": "RAITA", "quantity": 0},
        {"item_id": "RAITA", "quantity": "not-a-number"},
    ], menu)
    assert result == [{"item_id": "BIRYANI", "quantity": 2}]


def test_cart_details_uses_database_prices():
    lines, total = cart_details(
        [{"item_id": "BIRYANI", "quantity": 2}, {"item_id": "RAITA", "quantity": 1}],
        sample_menu(),
    )
    assert total == 980
    assert lines[0]["line_total_pkr"] == 900
