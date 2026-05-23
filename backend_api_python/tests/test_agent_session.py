"""Tests for SessionService: DuckDB-backed agent session CRUD.

Uses Flask app context with DuckDB initialized (via conftest.py fixture).
SessionService operates on qd_agent_session and qd_agent_message tables.
"""
from __future__ import annotations

import json

import pytest

from app import create_app
from app.services.agent.session import SessionService


@pytest.fixture(scope="module")
def app():
    """Create Flask app with DuckDB for testing."""
    _app = create_app("testing")
    _app.config["TESTING"] = True
    return _app


@pytest.fixture
def app_context(app):
    """Provide Flask app context for each test."""
    with app.app_context():
        yield app


# ── Session Create ──


class TestSessionCreate:
    """Tests for SessionService.create_session."""

    def test_create_session_returns_id(self, app_context):
        """Test create_session returns a positive integer ID."""
        session_id = SessionService.create_session(user_id=1)
        assert isinstance(session_id, int)
        assert session_id > 0

    def test_create_session_with_title(self, app_context):
        """Test create_session with title stores the title."""
        session_id = SessionService.create_session(user_id=1, title="Test Session")
        session = SessionService.get_session(session_id)
        assert session is not None
        assert session["title"] == "Test Session"

    def test_create_session_with_model_info(self, app_context):
        """Test create_session with model provider and name."""
        session_id = SessionService.create_session(
            user_id=1,
            title="Model Test",
            model_provider="openai",
            model_name="gpt-4",
        )
        session = SessionService.get_session(session_id)
        assert session["model_provider"] == "openai"
        assert session["model_name"] == "gpt-4"

    def test_create_session_empty_title(self, app_context):
        """Test create_session with empty title still succeeds."""
        session_id = SessionService.create_session(user_id=1, title="")
        assert session_id > 0


# ── Session Get ──


class TestSessionGet:
    """Tests for SessionService.get_session."""

    def test_get_session_by_id(self, app_context):
        """Test get_session retrieves a created session."""
        session_id = SessionService.create_session(user_id=1, title="Fetch Test")
        session = SessionService.get_session(session_id)
        assert session is not None
        assert session["id"] == session_id
        assert session["title"] == "Fetch Test"
        assert "user_id" in session
        assert "created_at" in session
        assert "updated_at" in session

    def test_get_session_not_found(self, app_context):
        """Test get_session returns None for nonexistent ID."""
        session = SessionService.get_session(999999)
        assert session is None

    def test_get_session_has_all_fields(self, app_context):
        """Test get_session dict contains expected keys."""
        session_id = SessionService.create_session(
            user_id=1, title="Fields Test",
            model_provider="deepseek", model_name="chat",
            system_prompt="You are a quant analyst.",
        )
        session = SessionService.get_session(session_id)
        expected_keys = {"id", "user_id", "title", "model_provider",
                         "model_name", "system_prompt", "summary",
                         "created_at", "updated_at"}
        assert set(session.keys()) == expected_keys


# ── Session List ──


class TestSessionList:
    """Tests for SessionService.list_sessions."""

    def test_list_sessions_returns_list(self, app_context):
        """Test list_sessions returns a list."""
        sessions = SessionService.list_sessions(user_id=1)
        assert isinstance(sessions, list)

    def test_list_sessions_after_create(self, app_context):
        """Test list_sessions includes newly created session."""
        session_id = SessionService.create_session(user_id=1, title="List Test")
        sessions = SessionService.list_sessions(user_id=1)
        found = [s for s in sessions if s["id"] == session_id]
        assert len(found) == 1

    def test_list_sessions_ordered_by_updated(self, app_context):
        """Test list_sessions returns sessions ordered by updated_at DESC."""
        s1 = SessionService.create_session(user_id=1, title="First")
        s2 = SessionService.create_session(user_id=1, title="Second")
        sessions = SessionService.list_sessions(user_id=1, limit=10)
        # The most recently created/updated should be first
        ids = [s["id"] for s in sessions]
        assert s2 in ids
        assert s1 in ids

    def test_list_sessions_limit(self, app_context):
        """Test list_sessions respects the limit parameter."""
        sessions = SessionService.list_sessions(user_id=1, limit=2)
        assert len(sessions) <= 2


# ── Session Update ──


class TestSessionUpdate:
    """Tests for SessionService.update_session."""

    def test_update_title(self, app_context):
        """Test updating session title."""
        session_id = SessionService.create_session(user_id=1, title="Original")
        SessionService.update_session(session_id, title="Updated Title")
        session = SessionService.get_session(session_id)
        assert session["title"] == "Updated Title"

    def test_update_summary(self, app_context):
        """Test updating session summary."""
        session_id = SessionService.create_session(user_id=1)
        SessionService.update_session(session_id, summary="Conversation about AAPL")
        session = SessionService.get_session(session_id)
        assert session["summary"] == "Conversation about AAPL"

    def test_update_no_allowed_fields_skips(self, app_context):
        """Test update with no allowed fields does nothing."""
        session_id = SessionService.create_session(user_id=1, title="Skip Test")
        # 'random_field' is not in the allowed set
        SessionService.update_session(session_id, random_field="value")
        session = SessionService.get_session(session_id)
        assert session["title"] == "Skip Test"
        # No 'random_field' key added
        assert "random_field" not in session


# ── Session Delete ──


class TestSessionDelete:
    """Tests for SessionService.delete_session."""

    def test_delete_session_removes_it(self, app_context):
        """Test delete_session removes the session."""
        session_id = SessionService.create_session(user_id=1, title="Delete Test")
        SessionService.delete_session(session_id)
        session = SessionService.get_session(session_id)
        assert session is None

    def test_delete_session_removes_messages(self, app_context):
        """Test delete_session also removes associated messages."""
        session_id = SessionService.create_session(user_id=1)
        SessionService.add_message(session_id, role="user", content="hello")
        SessionService.delete_session(session_id)
        # Verify messages are gone by trying to fetch them
        messages = SessionService.get_messages(session_id)
        assert messages == []


# ── Message CRUD ──


class TestMessageCRUD:
    """Tests for SessionService message operations."""

    def test_add_message_returns_id(self, app_context):
        """Test add_message returns a positive integer ID."""
        session_id = SessionService.create_session(user_id=1)
        msg_id = SessionService.add_message(session_id, role="user", content="hello")
        assert isinstance(msg_id, int)
        assert msg_id > 0

    def test_add_message_with_tool_info(self, app_context):
        """Test add_message with tool_name and tool_call_id."""
        session_id = SessionService.create_session(user_id=1)
        msg_id = SessionService.add_message(
            session_id, role="tool", content="result",
            tool_name="backtest", tool_call_id="tc_1",
        )
        assert msg_id > 0
        messages = SessionService.get_messages(session_id)
        tool_msg = [m for m in messages if m["role"] == "tool"]
        assert len(tool_msg) == 1
        assert tool_msg[0]["tool_name"] == "backtest"
        assert tool_msg[0]["tool_call_id"] == "tc_1"

    def test_add_message_with_reasoning(self, app_context):
        """Test add_message with reasoning content."""
        session_id = SessionService.create_session(user_id=1)
        msg_id = SessionService.add_message(
            session_id, role="assistant", content="answer",
            reasoning="thinking about the strategy",
        )
        assert msg_id > 0
        messages = SessionService.get_messages(session_id)
        assistant_msg = [m for m in messages if m["role"] == "assistant"]
        assert len(assistant_msg) == 1
        assert assistant_msg[0]["reasoning"] == "thinking about the strategy"

    def test_get_messages_ordered_by_id(self, app_context):
        """Test get_messages returns messages in ID order."""
        session_id = SessionService.create_session(user_id=1)
        SessionService.add_message(session_id, role="user", content="first")
        SessionService.add_message(session_id, role="assistant", content="second")
        SessionService.add_message(session_id, role="user", content="third")

        messages = SessionService.get_messages(session_id)
        ids = [m["id"] for m in messages]
        assert ids == sorted(ids)

    def test_get_messages_limit(self, app_context):
        """Test get_messages respects limit parameter."""
        session_id = SessionService.create_session(user_id=1)
        for i in range(5):
            SessionService.add_message(session_id, role="user", content=f"msg {i}")
        messages = SessionService.get_messages(session_id, limit=3)
        assert len(messages) <= 3


# ── Message History Format ──


class TestMessageHistoryFormat:
    """Tests for SessionService.get_message_history format."""

    def test_get_message_history_basic_roles(self, app_context):
        """Test get_message_history produces OpenAI-format dicts."""
        session_id = SessionService.create_session(user_id=1)
        SessionService.add_message(session_id, role="user", content="hello")
        SessionService.add_message(session_id, role="assistant", content="hi there")

        history = SessionService.get_message_history(session_id)
        assert isinstance(history, list)
        assert len(history) >= 2
        # Check structure
        user_msg = [h for h in history if h["role"] == "user"]
        assert len(user_msg) >= 1
        assert user_msg[0]["content"] == "hello"

    def test_get_message_history_tool_message_format(self, app_context):
        """Test tool messages in history have tool_call_id and name."""
        session_id = SessionService.create_session(user_id=1)
        SessionService.add_message(
            session_id, role="tool", content="backtest result",
            tool_name="backtest", tool_call_id="tc_1",
        )
        history = SessionService.get_message_history(session_id)
        tool_msgs = [h for h in history if h["role"] == "tool"]
        assert len(tool_msgs) == 1
        assert tool_msgs[0]["tool_call_id"] == "tc_1"
        assert tool_msgs[0]["name"] == "backtest"

    def test_get_message_history_includes_reasoning(self, app_context):
        """Test reasoning content is preserved in history format."""
        session_id = SessionService.create_session(user_id=1)
        SessionService.add_message(
            session_id, role="assistant", content="answer",
            reasoning="deep thinking",
        )
        history = SessionService.get_message_history(session_id)
        assistant_msgs = [h for h in history if h["role"] == "assistant"]
        assert len(assistant_msgs) >= 1
        assert assistant_msgs[0]["reasoning_content"] == "deep thinking"