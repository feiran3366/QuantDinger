"""Tests for watchlist pinned column and /watchlist/pin endpoint.

Pin/unpin watchlist symbols and verify ordering in get_watchlist endpoint.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-unit-tests")
os.environ.setdefault("ADMIN_USER", "testadmin")
os.environ.setdefault("ADMIN_PASSWORD", "testpass123")
os.environ.setdefault("TQDM_DISABLE", "1")

import tempfile

_TEST_DATA_DIR = tempfile.mkdtemp(prefix="axiquant_test_wl_pin_")
os.environ.setdefault("AXIQUANT_DATA_DIR", _TEST_DATA_DIR)

import pytest
from app import create_app
from app.utils.auth import generate_token


@pytest.fixture(scope="module")
def app():
    """Create application for testing."""
    application = create_app("testing")
    application.config["TESTING"] = True
    return application


@pytest.fixture
def client(app):
    """A test client for the app."""
    return app.test_client()


@pytest.fixture
def auth_client(client):
    """An authenticated test client with a real JWT token."""
    # Register a test user
    client.post(
        "/api/auth/register",
        json={
            "username": "wl_pin_tester",
            "password": "testpass123",
            "email": "wl_pin_tester@test.com",
        },
    )
    token = generate_token(user_id=1, username="wl_pin_tester", role="user")
    client.environ_base["HTTP_AUTHORIZATION"] = f"Bearer {token}"
    return client


def _add_symbol(auth_client, market, symbol, name=""):
    """Helper: add a symbol to the watchlist."""
    resp = auth_client.post(
        "/api/market/watchlist/add",
        json={"market": market, "symbol": symbol, "name": name or symbol},
    )
    data = resp.get_json()
    assert data.get("code") == 1, f"watchlist/add failed: {data}"


def _get_watchlist(auth_client):
    """Helper: fetch the watchlist and return data array."""
    resp = auth_client.get("/api/market/watchlist/get")
    data = resp.get_json()
    assert data.get("code") == 1, f"watchlist/get failed: {data}"
    return data["data"]


def _pin_symbol(auth_client, market, symbol, pinned=1):
    """Helper: pin or unpin a watchlist symbol via /watchlist/pin."""
    resp = auth_client.post(
        "/api/market/watchlist/pin",
        json={"market": market, "symbol": symbol, "pinned": pinned},
    )
    data = resp.get_json()
    assert data.get("code") == 1, f"watchlist/pin failed: {data}"


def test_pin_watchlist_symbol(auth_client):
    """Add two symbols, pin one, verify it appears first with pinned=1.

    Uses Forex market because equity markets (USStock, CNStock, HKStock)
    require name resolution which depends on external APIs unavailable in
    test. Forex falls back to symbol-as-name, so add always succeeds.
    """
    _add_symbol(auth_client, "Forex", "EURUSD")
    _add_symbol(auth_client, "Forex", "GBPUSD")

    # Initially both should have pinned=0
    items = _get_watchlist(auth_client)
    pinned_map = {i["symbol"]: i["pinned"] for i in items}
    assert pinned_map["EURUSD"] == 0
    assert pinned_map["GBPUSD"] == 0

    # Pin EURUSD (the older one)
    _pin_symbol(auth_client, "Forex", "EURUSD", pinned=1)

    # Now pinned items should come first (pinned DESC, id DESC)
    items = _get_watchlist(auth_client)
    pinned_map = {i["symbol"]: i["pinned"] for i in items}
    assert pinned_map["EURUSD"] == 1
    assert pinned_map["GBPUSD"] == 0

    # EURUSD (pinned) must appear before GBPUSD (unpinned).
    pos_eurusd = next(i for i, item in enumerate(items) if item["symbol"] == "EURUSD")
    pos_gbpusd = next(i for i, item in enumerate(items) if item["symbol"] == "GBPUSD")
    assert pos_eurusd < pos_gbpusd, "Pinned symbol should appear before unpinned one"


def test_unpin_watchlist_symbol(auth_client):
    """Add a symbol, pin then unpin, verify pinned=0."""
    _add_symbol(auth_client, "Forex", "USDJPY")

    # Pin it
    _pin_symbol(auth_client, "Forex", "USDJPY", pinned=1)

    items = _get_watchlist(auth_client)
    pinned_map = {i["symbol"]: i["pinned"] for i in items}
    assert pinned_map["USDJPY"] == 1

    # Unpin it (set pinned back to 0)
    _pin_symbol(auth_client, "Forex", "USDJPY", pinned=0)

    items = _get_watchlist(auth_client)
    pinned_map = {i["symbol"]: i["pinned"] for i in items}
    assert pinned_map["USDJPY"] == 0