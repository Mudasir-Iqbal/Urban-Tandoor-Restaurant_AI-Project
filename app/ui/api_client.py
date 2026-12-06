"""Small HTTP client for the Streamlit frontend and versioned FastAPI routes."""
from __future__ import annotations

import os
from typing import Any

import requests


class APIError(RuntimeError):
    """Raised when the backend cannot complete a request."""


def api_root(base_url: str | None = None) -> str:
    """Return the normalized /api/v1 root for a backend base URL."""
    raw = (base_url or os.getenv("API_BASE_URL", "")).strip().rstrip("/")
    if not raw:
        return ""
    if raw.endswith("/api/v1"):
        return raw
    return f"{raw}/api/v1"


class RestaurantAPI:
    def __init__(self, base_url: str | None = None, timeout: float = 8.0):
        self.root = api_root(base_url)
        self.timeout = timeout
        self.session = requests.Session()

    @property
    def configured(self) -> bool:
        return bool(self.root)

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        if not self.configured:
            raise APIError("API_BASE_URL is not configured.")
        url = f"{self.root}/{path.lstrip('/')}"
        try:
            request_timeout = kwargs.pop("request_timeout", self.timeout)
            response = self.session.request(method, url, timeout=request_timeout, **kwargs)
        except requests.RequestException as exc:
            raise APIError(f"Could not reach the FastAPI backend: {exc}") from exc
        if response.status_code == 204:
            return None
        try:
            payload = response.json()
        except ValueError:
            payload = {"detail": response.text or "Unexpected backend response."}
        if not response.ok:
            detail = payload.get("detail", payload) if isinstance(payload, dict) else payload
            raise APIError(f"Backend returned HTTP {response.status_code}: {detail}")
        return payload

    def upload_excel_knowledge(self, filename: str, file_bytes: bytes, admin_token: str) -> dict[str, Any]:
        return self._request(
            "POST", "knowledge/excel/upload",
            files={"file": (filename, file_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
            headers={"X-Admin-Token": admin_token},
            request_timeout=240,
        )

    def chat_turn(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "chat/turn", json=payload, request_timeout=90)

    def health(self) -> dict[str, Any]:
        return self._request("GET", "health")

    def list_menu(self, **filters: Any) -> dict[str, Any]:
        clean = {key: value for key, value in filters.items() if value is not None}
        return self._request("GET", "menu", params=clean)

    def create_menu_item(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "menu", json=payload)

    def update_menu_item(self, item_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PATCH", f"menu/{item_id}", json=payload)

    def delete_menu_item(self, item_id: str) -> None:
        self._request("DELETE", f"menu/{item_id}")
