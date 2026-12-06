from unittest.mock import Mock, patch

import pytest
import requests

from app.ui.api_client import APIError, RestaurantAPI, api_root


def test_api_root_normalizes_backend_url():
    assert api_root("https://api.example.com") == "https://api.example.com/api/v1"
    assert api_root("https://api.example.com/api/v1/") == "https://api.example.com/api/v1"
    assert api_root("") == ""


def test_client_requires_configuration():
    client = RestaurantAPI("")
    assert client.configured is False
    with pytest.raises(APIError, match="not configured"):
        client.health()


@patch("app.ui.api_client.requests.Session.request")
def test_list_menu_uses_versioned_endpoint(mock_request):
    mock_request.return_value = Mock(status_code=200, ok=True, json=lambda: {"items": [], "total": 0})
    result = RestaurantAPI("https://api.example.com").list_menu(limit=20)
    assert result["total"] == 0
    args, kwargs = mock_request.call_args
    assert args[0] == "GET"
    assert args[1] == "https://api.example.com/api/v1/menu"
    assert kwargs["params"] == {"limit": 20}


@patch("app.ui.api_client.requests.Session.request")
def test_backend_error_becomes_api_error(mock_request):
    mock_request.return_value = Mock(status_code=503, ok=False, json=lambda: {"detail": "Database unavailable"})
    with pytest.raises(APIError, match="503"):
        RestaurantAPI("https://api.example.com").health()


@patch("app.ui.api_client.requests.Session.request")
def test_network_error_becomes_api_error(mock_request):
    mock_request.side_effect = requests.ConnectionError("offline")
    with pytest.raises(APIError, match="Could not reach"):
        RestaurantAPI("https://api.example.com").health()
