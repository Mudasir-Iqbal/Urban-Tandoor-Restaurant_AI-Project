# Urban Tandoor Platform

A clean, modular restaurant technology platform built around **FastAPI + MongoDB**, with AI capabilities kept as optional services rather than hard dependencies of the core application.

This repository is a fresh implementation. It uses the restaurant-domain requirements as a reference, but does not copy the previous application's structure or code.

## Current foundation

- Versioned REST API under `/api/v1`.
- MongoDB connection lifecycle with lazy initialization and explicit health reporting.
- Repository layer separating persistence from HTTP handlers.
- Pydantic request validation and bounded pagination.
- Menu CRUD endpoints with duplicate protection and timestamps.
- Search/filter by name, description, tags, category and availability.
- CORS allow-list from environment settings.
- Unit tests using mongomock, so repository tests do not need a live Atlas cluster.
- AI keys are optional. The API can start without Gemini credentials.

## Architecture

```text
Client / Web UI
      |
      v
FastAPI routes  ---- Pydantic validation
      |
      v
Repository layer
      |
      v
MongoDB Atlas
      |
      +---- Menu / Categories / Branches
      +---- Inventory / Stock movements
      +---- Orders / Customers
      +---- Chat sessions / Knowledge documents

AI orchestration (planned, isolated)
      |
      +---- Retrieval and grounded menu answers
      +---- Tool-based cart assistant
      +---- Embeddings and semantic search
```

## Quick start

Python 3.11 or newer is required.

```bash
python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload
```

Open:
- API docs: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/api/v1/health

The API starts without MongoDB, but database-backed routes will return a connection error until MongoDB is configured. Set `MONGODB_URI` and `MONGODB_DATABASE` in `.env`.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Application and database status |
| GET | `/api/v1/menu` | List, paginate and filter menu |
| GET | `/api/v1/menu/{item_id}` | Read one menu item |
| POST | `/api/v1/menu` | Create a menu item |
| PATCH | `/api/v1/menu/{item_id}` | Partially update a menu item |
| DELETE | `/api/v1/menu/{item_id}` | Delete a menu item |

Example create request:

```json
{
  "item_id": "DISH-001",
  "name": "Chicken Biryani",
  "description": "Aromatic rice with chicken",
  "category": "Pakistani",
  "price_pkr": 450,
  "is_available": true,
  "tags": ["rice", "spicy"],
  "allergens": [],
  "branch_ids": ["KHI-01"]
}
```

List filters:
`GET /api/v1/menu?q=biryani&category=Pakistani&available_only=true&offset=0&limit=20`

## Tests and quality

```bash
pytest
ruff check .
```

## MongoDB Atlas setup

1. Create an Atlas cluster and database user.
2. Add the deployment machine's IP to Network Access. Avoid opening access to the whole internet for production.
3. Copy the Python driver connection string into `MONGODB_URI` in your local `.env`.
4. Set `MONGODB_DATABASE=urban_tandoor`.
5. Never commit `.env`, database passwords, or API keys.

## Engineering principles

- Business rules belong in services, not prompts or UI components.
- The LLM must never invent prices, availability, discounts or order status.
- All cart prices must be calculated server-side from stored menu data.
- Inventory availability must be checked against the selected branch.
- Order placement must be a separate explicit operation with an auditable state transition.
- AI provider failures must not take down menu, inventory or order CRUD.
- Sensitive operations will require authentication and role-based authorization before production use.

## Roadmap

1. **Foundation (current):** API structure, MongoDB adapter, menu CRUD and tests.
2. **Restaurant data model:** branches, categories, recipes, ingredients, inventory and stock movements.
3. **Operations:** order lifecycle, cart validation, availability and audit events.
4. **AI assistant:** grounded retrieval, tool calling, session persistence and safe fallbacks.
5. **Admin and customer interfaces:** role-aware dashboard and responsive ordering experience.
6. **Production hardening:** authentication, rate limits, observability, CI and deployment.

Features marked as roadmap are not implemented yet. No production-readiness claim is made until integration tests and deployment checks pass.
