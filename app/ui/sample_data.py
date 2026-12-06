"""Clearly labelled demo data for frontend development before Atlas is connected."""
from copy import deepcopy

BRANCHES = [
    {"branch_id": "KHI-01", "name": "DHA Phase 6", "city": "Karachi", "status": "Open"},
    {"branch_id": "KHI-02", "name": "Gulshan-e-Iqbal", "city": "Karachi", "status": "Open"},
    {"branch_id": "LHR-01", "name": "Gulberg", "city": "Lahore", "status": "Coming soon"},
]

MENU = [
    {"item_id": "DISH-001", "name": "Chicken Biryani", "description": "Fragrant basmati rice with spiced chicken.", "category": "Rice", "price_pkr": 520, "is_available": True, "tags": ["popular", "spicy"], "allergens": [], "branch_ids": ["KHI-01", "KHI-02"]},
    {"item_id": "DISH-002", "name": "Beef Seekh Kebab", "description": "Char-grilled minced beef kebabs.", "category": "BBQ", "price_pkr": 680, "is_available": True, "tags": ["bbq"], "allergens": [], "branch_ids": ["KHI-01", "KHI-02"]},
    {"item_id": "DISH-003", "name": "Chicken Karahi", "description": "Traditional chicken karahi for sharing.", "category": "Karahi", "price_pkr": 1450, "is_available": True, "tags": ["signature"], "allergens": [], "branch_ids": ["KHI-01"]},
    {"item_id": "DISH-004", "name": "Tandoori Roti", "description": "Freshly baked clay-oven bread.", "category": "Bread", "price_pkr": 55, "is_available": True, "tags": ["vegetarian"], "allergens": ["gluten"], "branch_ids": ["KHI-01", "KHI-02"]},
    {"item_id": "DISH-005", "name": "Mint Lemonade", "description": "Fresh mint, lemon and chilled soda.", "category": "Drinks", "price_pkr": 220, "is_available": False, "tags": ["cold"], "allergens": [], "branch_ids": ["KHI-02"]},
    {"item_id": "DISH-006", "name": "Daal Makhani", "description": "Slow-cooked black lentils with butter.", "category": "Vegetarian", "price_pkr": 490, "is_available": True, "tags": ["vegetarian"], "allergens": ["dairy"], "branch_ids": ["KHI-01", "KHI-02"]},
]

INVENTORY = [
    {"ingredient": "Chicken", "unit": "kg", "on_hand": 38, "reorder_level": 15, "branch_id": "KHI-01", "cost": 720},
    {"ingredient": "Basmati rice", "unit": "kg", "on_hand": 52, "reorder_level": 20, "branch_id": "KHI-01", "cost": 310},
    {"ingredient": "Cooking oil", "unit": "L", "on_hand": 8, "reorder_level": 12, "branch_id": "KHI-01", "cost": 560},
    {"ingredient": "Beef mince", "unit": "kg", "on_hand": 6, "reorder_level": 10, "branch_id": "KHI-01", "cost": 1180},
    {"ingredient": "Wheat flour", "unit": "kg", "on_hand": 28, "reorder_level": 12, "branch_id": "KHI-02", "cost": 155},
    {"ingredient": "Fresh mint", "unit": "kg", "on_hand": 2, "reorder_level": 4, "branch_id": "KHI-02", "cost": 260},
]

ORDERS = [
    {"order_id": "UT-2401", "branch_id": "KHI-01", "customer": "Walk-in", "items": 3, "total": 1975, "status": "Completed", "channel": "Dine-in"},
    {"order_id": "UT-2402", "branch_id": "KHI-02", "customer": "Ayesha K.", "items": 2, "total": 740, "status": "Preparing", "channel": "Pickup"},
    {"order_id": "UT-2403", "branch_id": "KHI-01", "customer": "Walk-in", "items": 4, "total": 2460, "status": "Completed", "channel": "Dine-in"},
    {"order_id": "UT-2404", "branch_id": "KHI-01", "customer": "Hamza R.", "items": 2, "total": 900, "status": "New", "channel": "Delivery"},
    {"order_id": "UT-2405", "branch_id": "KHI-02", "customer": "Sara M.", "items": 3, "total": 1510, "status": "Completed", "channel": "Delivery"},
]

def fresh_menu():
    return deepcopy(MENU)

def fresh_inventory():
    return deepcopy(INVENTORY)

def fresh_orders():
    return deepcopy(ORDERS)
