# Urban Tandoor Platform

A restaurant operations workspace built with **Streamlit + FastAPI + MongoDB**. The frontend is designed as a professional admin dashboard, while the backend owns persistent business data and validation.

This is a fresh implementation inspired by the restaurant-domain requirements, not a verbatim copy of the older project.

## Current implementation

### Persistent FastAPI foundation
- Versioned REST API under `/api/v1`.
- MongoDB connection lifecycle and explicit health reporting.
- Menu CRUD with validation, duplicate protection, timestamps and search/filter.
- Protected Excel knowledge ingestion endpoint. It reads every sheet in an `.xlsx` workbook, skips empty rows, generates Gemini embeddings and upserts source rows into MongoDB `knowledge_chunks`.
- Upload validation: 10 MB and 5,000 non-empty rows maximum; same workbook re-uploads update the same row documents.
- Repository layer and automated tests using mongomock.

### Streamlit MVP
- Professional operations overview with KPIs and charts.
- Menu management connected to the existing FastAPI menu endpoints when `API_BASE_URL` is configured.
- Branch directory with multiple sample locations.
- Inventory table, reorder alerts and session-only stock adjustment demo.
- Cart builder, sample order creation and order-status queue.
- Gemini-powered menu assistant, grounded on the current menu snapshot.
- Knowledge base page with workbook preview, upload and embedding progress/results.
- Sales analytics with clearly labelled illustrative sample figures.
- Graceful demo mode when the API is not configured or unavailable.

**Data persistence boundary:** only menu operations are connected to the current FastAPI/MongoDB backend. Branches, inventory, orders/cart and analytics currently use sample data held in the Streamlit session. They are UI prototypes, not persistent operational records. Their FastAPI schemas, repositories, authorization and tests are subsequent backend work.

## Architecture

```text
Streamlit Community Cloud
  |-- Overview / Menu / Branches / Inventory
  |-- Cart & Orders / Gemini Assistant / Analytics
  |
  | HTTPS via API_BASE_URL
  v
FastAPI service (/api/v1)
  |-- Health
  |-- Menu CRUD
  |-- Protected Excel ingestion
  |\n  v\nMongoDB Atlas\n  |-- menu_items\n  |-- knowledge_chunks (row text + Gemini vector)

Gemini API (optional)
  |-- Menu-grounded natural-language responses
```

Streamlit Community Cloud hosts the Streamlit frontend. FastAPI must be deployed separately, and MongoDB Atlas must be configured independently.

## Run locally

Python 3.11 or newer is required.

```bash
python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

pip install -e ".[dev,dashboard]"
cp .env.example .env
```

Start the backend in terminal 1:

```bash
uvicorn app.main:app --reload
```

Start the Streamlit UI in terminal 2:

```bash
streamlit run streamlit_app.py
```

Local Streamlit secrets can be stored in `.streamlit/secrets.toml` (do not commit this file):

```toml
API_BASE_URL = "http://127.0.0.1:8000"
GOOGLE_API_KEY = "your-gemini-api-key"
GEMINI_MODEL = "gemini-2.0-flash"
KNOWLEDGE_UPLOAD_TOKEN = "same-long-random-token-as-backend"
```

The API client automatically appends `/api/v1` to the backend base URL. You can also set `API_BASE_URL`, `GOOGLE_API_KEY` and `GEMINI_MODEL` as environment variables.

## Deploy Streamlit Community Cloud

1. Push this repository to GitHub.
2. In Streamlit Community Cloud, create an app from this repository and select branch `main`.
3. Set the app file path to `streamlit_app.py`.
4. Add the secrets below in the app's **Advanced settings / Secrets**.
5. Deploy only after the FastAPI backend is reachable over HTTPS.

```toml
API_BASE_URL = "https://YOUR-FASTAPI-HOST"
GOOGLE_API_KEY = "your-gemini-api-key"
GEMINI_MODEL = "gemini-2.0-flash"
```

Do not include `/api/v1` in `API_BASE_URL`; the frontend adds it. Never commit real API keys, MongoDB credentials or `.streamlit/secrets.toml`.

## Backend API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Application and database status |
| GET | `/api/v1/menu` | List, paginate and filter menu |
| GET | `/api/v1/menu/{item_id}` | Read one menu item |
| POST | `/api/v1/menu` | Create a menu item |
| PATCH | `/api/v1/menu/{item_id}` | Partially update a menu item |
| DELETE | `/api/v1/menu/{item_id}` | Delete a menu item |\n| POST | `/api/v1/knowledge/excel/upload` | Protected Excel ingestion and Gemini embeddings |

## Tests and quality

```bash
pip install -e ".[dev,dashboard]"
pytest
ruff check . --select E4,E7,E9,F
```

The API tests use mongomock and do not require a live Atlas cluster. The Streamlit API-client tests mock HTTP requests.

## MongoDB Atlas setup

1. Create an Atlas cluster and database user.
2. Add the backend host's outbound IP to Network Access. Avoid unrestricted access for production.
3. Set `MONGODB_URI` and `MONGODB_DATABASE=urban_tandoor` in the FastAPI host's environment.
4. Set `GOOGLE_API_KEY`, `GOOGLE_EMBEDDING_MODEL=gemini-embedding-001` and a long random `KNOWLEDGE_UPLOAD_TOKEN` on the backend. Set the exact same upload token in Streamlit secrets.\n5. Never commit database passwords, upload tokens or API keys.

## Excel knowledge embeddings\n\nThe upload endpoint stores one MongoDB document per non-empty spreadsheet row in `knowledge_chunks`, including source filename, sheet, row number, original fields, model ID and embedding vector. The selected text embedding model is `gemini-embedding-001` (3,072 dimensions by default). To run semantic search with MongoDB Atlas, create an Atlas Vector Search index named `knowledge_vector_index` on `knowledge_chunks`, with the `embedding` field configured as a 3,072-dimensional vector using cosine similarity. Re-uploading identical workbook content is idempotent for matching rows. This MVP stores vectors; chatbot retrieval over this collection is a separate integration step.\n\nThe upload route requires `X-Admin-Token`; keep `KNOWLEDGE_UPLOAD_TOKEN` identical in the backend host and Streamlit secrets. The current project does not yet have user login/role-based authorization, so do not expose the dashboard as a public admin console.\n\n## Engineering and production boundary

- The LLM must not invent prices, availability, discounts or order status.
- Cart prices must be calculated server-side from stored menu data before production ordering.
- Inventory must be checked against the selected branch.
- Order placement requires a persistent order API and auditable state transitions.
- AI provider failures must not take down menu CRUD.
- Authentication, role-based access, branch-level permissions, rate limiting, monitoring and persistent order/inventory APIs are required before real staff or customer use.

## Roadmap

1. **Completed foundation:** API structure, MongoDB adapter, menu CRUD and tests.
2. **Streamlit MVP:** operations dashboard, API-connected menu CRUD, demo branches/inventory/orders, Gemini menu assistant and sample analytics.
3. **Persistent operations:** branch, category, ingredient, stock movement, cart and order APIs with tests.
4. **Production security:** authentication, roles, audit trail, rate limits and observability.
5. **Deployment verification:** live FastAPI host, MongoDB Atlas connection, Streamlit secrets and end-to-end checks.

No production-readiness claim is made until the live services, security controls and integration tests have been verified.
