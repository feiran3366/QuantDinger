"""Tests for indicator pinned column and ordering.

Pin/unpin indicators and verify ordering in getIndicators endpoint.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-unit-tests")
os.environ.setdefault("ADMIN_USER", "testadmin")
os.environ.setdefault("ADMIN_PASSWORD", "testpass123")
os.environ.setdefault("TQDM_DISABLE", "1")

import tempfile

_TEST_DATA_DIR = tempfile.mkdtemp(prefix="axiquant_test_pin_")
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
    """An authenticated test client with a real JWT token.

    We create a user via the register endpoint, then use generate_token
    to produce a valid Bearer token so @login_required succeeds.
    """
    # Register a test user
    client.post(
        "/api/auth/register",
        json={
            "username": "pin_tester",
            "password": "testpass123",
            "email": "pin_tester@test.com",
        },
    )
    token = generate_token(user_id=1, username="pin_tester", role="user")
    client.environ_base["HTTP_AUTHORIZATION"] = f"Bearer {token}"
    return client


def _create_indicator(auth_client, name="Test Indicator", code="df = df.copy()"):
    """Helper: create an indicator via saveIndicator and return its id."""
    resp = auth_client.post(
        "/api/indicator/saveIndicator",
        json={"id": 0, "name": name, "code": code},
    )
    data = resp.get_json()
    assert data.get("code") == 1, f"saveIndicator failed: {data}"
    return data["data"]["id"]


def _get_indicators(auth_client):
    """Helper: fetch the indicator list and return data array."""
    resp = auth_client.get("/api/indicator/getIndicators")
    data = resp.get_json()
    assert data.get("code") == 1, f"getIndicators failed: {data}"
    return data["data"]


def _pin_indicator(auth_client, indicator_id, pinned=1):
    """Helper: pin or unpin an indicator by updating only the pinned field."""
    # Fetch current indicator data to preserve name/code
    indicators = _get_indicators(auth_client)
    target = None
    for ind in indicators:
        if ind["id"] == indicator_id:
            target = ind
            break
    assert target is not None, f"Indicator {indicator_id} not found in list"

    resp = auth_client.post(
        "/api/indicator/saveIndicator",
        json={
            "id": indicator_id,
            "name": target["name"],
            "code": target["code"],
            "pinned": pinned,
        },
    )
    assert resp.get_json().get("code") == 1, f"pin update failed: {resp.get_json()}"


def test_pin_indicator(auth_client):
    """Create two indicators, pin one, verify it appears first with pinned=1."""
    id_a = _create_indicator(auth_client, name="Indicator A", code="df_a = df.copy()")
    id_b = _create_indicator(auth_client, name="Indicator B", code="df_b = df.copy()")

    # Initially both should have pinned=0
    indicators = _get_indicators(auth_client)
    pinned_map = {i["id"]: i["pinned"] for i in indicators}
    assert pinned_map[id_a] == 0
    assert pinned_map[id_b] == 0

    # Pin indicator A (the older one)
    _pin_indicator(auth_client, id_a, pinned=1)

    # Now pinned indicators should come first (pinned DESC, id DESC)
    indicators = _get_indicators(auth_client)
    pinned_map = {i["id"]: i["pinned"] for i in indicators}
    assert pinned_map[id_a] == 1
    assert pinned_map[id_b] == 0

    # Find the position of id_a and id_b relative to each other.
    # id_a (pinned) must appear before id_b (unpinned) regardless of id order.
    pos_a = next(i for i, ind in enumerate(indicators) if ind["id"] == id_a)
    pos_b = next(i for i, ind in enumerate(indicators) if ind["id"] == id_b)
    assert pos_a < pos_b, "Pinned indicator should appear before unpinned one"


def test_unpin_indicator(auth_client):
    """Create indicator, pin then unpin, verify pinned=0 and ordering restored."""
    id_c = _create_indicator(auth_client, name="Indicator C", code="df_c = df.copy()")
    id_d = _create_indicator(auth_client, name="Indicator D", code="df_d = df.copy()")

    # Pin indicator C
    _pin_indicator(auth_client, id_c, pinned=1)

    indicators = _get_indicators(auth_client)
    pinned_map = {i["id"]: i["pinned"] for i in indicators}
    assert pinned_map[id_c] == 1

    # id_c (pinned) must appear before id_d (unpinned)
    pos_c = next(i for i, ind in enumerate(indicators) if ind["id"] == id_c)
    pos_d = next(i for i, ind in enumerate(indicators) if ind["id"] == id_d)
    assert pos_c < pos_d, "Pinned indicator C should appear before unpinned D"

    # Unpin indicator C (set pinned back to 0)
    _pin_indicator(auth_client, id_c, pinned=0)

    indicators = _get_indicators(auth_client)
    pinned_map = {i["id"]: i["pinned"] for i in indicators}
    assert pinned_map[id_c] == 0
    assert pinned_map[id_d] == 0

    # Both unpinned now: ordered by id DESC, so newer (id_d) should appear
    # before older (id_c) among indicators with same pinned status.
    # We check relative order within the unpinned group.
    pos_c = next(i for i, ind in enumerate(indicators) if ind["id"] == id_c)
    pos_d = next(i for i, ind in enumerate(indicators) if ind["id"] == id_d)
    assert pos_d < pos_c, "After unpin, id_d (newer) should appear before id_c (older)"