"""Tests for AgentLoop: initialization, event emission, cancellation, and context helpers.

The full ReAct loop requires a working LLM, so we focus on testing the
loop infrastructure: init, _emit, cancel, and the compression helper
functions that operate on message lists.
"""
from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest


# ── AgentLoop Initialization ──


class TestAgentLoopInit:
    """Tests for AgentLoop constructor."""

    def test_init_with_defaults(self):
        """Test AgentLoop initializes with default parameters."""
        from app.services.agent.loop import AgentLoop
        from app.services.agent.tools import ToolRegistry
        from app.services.agent.memory import WorkspaceMemory

        registry = ToolRegistry()
        mock_llm = MagicMock()
        loop = AgentLoop(registry=registry, llm=mock_llm)

        assert loop.registry is registry
        assert loop.llm is mock_llm
        assert loop.memory is not None  # default WorkspaceMemory
        assert loop.max_iterations == 50
        assert loop._event_callback is None
        assert loop._cancelled is False
        assert loop._called_ok == set()

    def test_init_with_event_callback(self):
        """Test AgentLoop stores event_callback."""
        from app.services.agent.loop import AgentLoop
        from app.services.agent.tools import ToolRegistry

        callback = MagicMock()
        loop = AgentLoop(
            registry=ToolRegistry(),
            llm=MagicMock(),
            event_callback=callback,
        )
        assert loop._event_callback is callback

    def test_init_with_custom_memory(self):
        """Test AgentLoop uses provided WorkspaceMemory."""
        from app.services.agent.loop import AgentLoop
        from app.services.agent.tools import ToolRegistry
        from app.services.agent.memory import WorkspaceMemory

        memory = WorkspaceMemory(run_dir="/tmp/test_run")
        loop = AgentLoop(
            registry=ToolRegistry(),
            llm=MagicMock(),
            memory=memory,
        )
        assert loop.memory is memory
        assert loop.memory.run_dir == "/tmp/test_run"

    def test_init_with_custom_max_iterations(self):
        """Test AgentLoop respects custom max_iterations."""
        from app.services.agent.loop import AgentLoop
        from app.services.agent.tools import ToolRegistry

        loop = AgentLoop(
            registry=ToolRegistry(),
            llm=MagicMock(),
            max_iterations=10,
        )
        assert loop.max_iterations == 10

    def test_init_with_persistent_memory(self):
        """Test AgentLoop stores persistent_memory."""
        from app.services.agent.loop import AgentLoop
        from app.services.agent.tools import ToolRegistry

        mock_pm = MagicMock()
        loop = AgentLoop(
            registry=ToolRegistry(),
            llm=MagicMock(),
            persistent_memory=mock_pm,
        )
        assert loop._persistent_memory is mock_pm


# ── AgentLoop _emit ──


class TestAgentLoopEmit:
    """Tests for AgentLoop._emit event callback mechanism."""

    def _make_loop(self, callback=None):
        """Helper: create an AgentLoop with optional event_callback."""
        from app.services.agent.loop import AgentLoop
        from app.services.agent.tools import ToolRegistry

        return AgentLoop(
            registry=ToolRegistry(),
            llm=MagicMock(),
            event_callback=callback,
        )

    def test_emit_calls_callback(self):
        """Test _emit invokes the registered callback."""
        callback = MagicMock()
        loop = self._make_loop(callback=callback)
        loop._emit("tool_call", {"tool": "backtest"})
        callback.assert_called_once_with("tool_call", {"tool": "backtest"})

    def test_emit_no_callback_no_error(self):
        """Test _emit silently skips when no callback registered."""
        loop = self._make_loop()
        # Should not raise any exception
        loop._emit("tool_call", {"tool": "backtest"})

    def test_emit_callback_exception_suppressed(self):
        """Test _emit suppresses callback exceptions."""
        bad_callback = MagicMock(side_effect=RuntimeError("callback bug"))
        loop = self._make_loop(callback=bad_callback)
        # Should not raise — _emit catches exceptions silently
        loop._emit("tool_call", {"tool": "backtest"})
        bad_callback.assert_called_once()

    def test_emit_multiple_events(self):
        """Test _emit delivers multiple distinct events."""
        callback = MagicMock()
        loop = self._make_loop(callback=callback)
        loop._emit("text_delta", {"delta": "thinking"})
        loop._emit("tool_result", {"tool": "indicator", "status": "ok"})
        assert callback.call_count == 2


# ── AgentLoop cancel ──


class TestAgentLoopCancel:
    """Tests for AgentLoop.cancel method."""

    def _make_loop(self):
        """Helper: create a fresh AgentLoop."""
        from app.services.agent.loop import AgentLoop
        from app.services.agent.tools import ToolRegistry

        return AgentLoop(
            registry=ToolRegistry(),
            llm=MagicMock(),
        )

    def test_cancel_sets_flag(self):
        """Test cancel() sets _cancelled flag."""
        loop = self._make_loop()
        assert loop._cancelled is False
        loop.cancel()
        assert loop._cancelled is True

    def test_cancel_idempotent(self):
        """Test calling cancel() multiple times keeps flag True."""
        loop = self._make_loop()
        loop.cancel()
        loop.cancel()
        assert loop._cancelled is True


# ── Context compression helpers ──


class TestMicrocompact:
    """Tests for _microcompact: Layer 1 tool result pruning."""

    def test_prunes_old_tool_results(self):
        """Test old tool results beyond KEEP_RECENT are cleared."""
        from app.services.agent.loop import _microcompact, KEEP_RECENT

        # Create more tool messages than KEEP_RECENT so older ones get pruned
        messages = []
        for i in range(KEEP_RECENT + 3):
            messages.append({"role": "tool", "content": f"result {i} " + "x" * 200})
        _microcompact(messages)
        # The oldest (KEEP_RECENT + 3 - KEEP_RECENT = 3) messages should be cleared
        cleared = [m for m in messages if m["content"] == "[cleared]"]
        assert len(cleared) == KEEP_RECENT + 3 - KEEP_RECENT
        # The most recent KEEP_RECENT messages should be intact
        for msg in messages[-KEEP_RECENT:]:
            assert msg["content"] != "[cleared]"

    def test_keeps_short_tool_results(self):
        """Test short tool results (<= 100 chars) are not cleared."""
        from app.services.agent.loop import _microcompact

        messages = [
            {"role": "tool", "content": "short"},
            {"role": "tool", "content": "also short"},
            {"role": "tool", "content": "recent short"},
        ]
        _microcompact(messages)
        # All are short (under 100 chars) so none should be cleared
        assert messages[0]["content"] == "short"
        assert messages[1]["content"] == "also short"

    def test_preserves_recent_n_tool_results(self):
        """Test the most recent KEEP_RECENT tool results stay intact."""
        from app.services.agent.loop import _microcompact, KEEP_RECENT

        messages = [
            {"role": "tool", "content": "old " + "x" * 200},
            {"role": "tool", "content": "old " + "x" * 200},
            {"role": "tool", "content": "recent1 " + "x" * 200},
            {"role": "tool", "content": "recent2 " + "x" * 200},
            {"role": "tool", "content": "recent3 " + "x" * 200},
        ]
        _microcompact(messages)
        # The last KEEP_RECENT (3) tool results should be intact
        for msg in messages[-KEEP_RECENT:]:
            assert msg["content"] != "[cleared]"


class TestContextCollapse:
    """Tests for _context_collapse: Layer 2 long text folding."""

    def test_collapses_long_text_in_old_messages(self):
        """Test long text in older messages gets head+tail preserved."""
        from app.services.agent.loop import _context_collapse, COLLAPSE_PRESERVE_RECENT

        long_content = "A" * 5000
        # Need more than COLLAPSE_PRESERVE_RECENT + 1 body messages
        # so the older ones get collapsed
        messages = [
            {"role": "system", "content": "system prompt"},
            {"role": "user", "content": long_content},
            {"role": "assistant", "content": "response 1"},
            {"role": "user", "content": "question 2"},
            {"role": "assistant", "content": "response 2"},
        ]
        # Add enough recent messages to exceed COLLAPSE_PRESERVE_RECENT
        for i in range(COLLAPSE_PRESERVE_RECENT + 2):
            messages.append({"role": "assistant", "content": f"recent {i}"})
        _context_collapse(messages)
        # The long user message should have been collapsed (it's not in recent preserve window)
        collapsed = messages[1]["content"]
        assert "chars collapsed" in collapsed

    def test_preserves_recent_messages(self):
        """Test recent messages are not collapsed."""
        from app.services.agent.loop import _context_collapse, COLLAPSE_PRESERVE_RECENT

        messages = [
            {"role": "system", "content": "system"},
            {"role": "user", "content": "A" * 5000},
        ]
        # With only 2 messages, no collapse should happen
        _context_collapse(messages)
        # The user message stays intact because there aren't enough
        # messages beyond the recent preserve window
        assert messages[1]["content"] == "A" * 5000

    def test_skips_cleared_messages(self):
        """Test [cleared] messages are not collapsed further."""
        from app.services.agent.loop import _context_collapse

        messages = [
            {"role": "system", "content": "system"},
            {"role": "user", "content": "[cleared]"},
            {"role": "user", "content": "A" * 5000},
            {"role": "assistant", "content": "r1"},
            {"role": "assistant", "content": "r2"},
            {"role": "assistant", "content": "r3"},
            {"role": "assistant", "content": "r4"},
            {"role": "assistant", "content": "r5"},
            {"role": "assistant", "content": "r6"},
        ]
        _context_collapse(messages)
        # [cleared] should stay [cleared]
        assert messages[1]["content"] == "[cleared]"


class TestEstimateTokens:
    """Tests for estimate_tokens helper."""

    def test_estimate_basic(self):
        """Test estimate_tokens gives a reasonable count."""
        from app.services.agent.loop import estimate_tokens

        messages = [{"role": "user", "content": "Hello world"}]
        tokens = estimate_tokens(messages)
        # ~4 chars per token, should be roughly 5-10 tokens
        assert tokens > 0

    def test_estimate_empty(self):
        """Test estimate_tokens with empty list."""
        from app.services.agent.loop import estimate_tokens

        tokens = estimate_tokens([])
        assert tokens == 0


class TestFixToolPairs:
    """Tests for _fix_tool_pairs: orphan repair after compression."""

    def test_removes_orphaned_tool_results(self):
        """Test orphaned tool results (no matching tool_call) are removed."""
        from app.services.agent.loop import _fix_tool_pairs

        messages = [
            {"role": "system", "content": "system"},
            {"role": "assistant", "content": "", "tool_calls": [
                {"id": "tc_1", "function": {"name": "backtest"}},
            ]},
            {"role": "tool", "tool_call_id": "tc_1", "name": "backtest", "content": "result"},
            {"role": "tool", "tool_call_id": "tc_orphan", "name": "unknown", "content": "orphaned"},
            {"role": "assistant", "content": "done"},
        ]
        _fix_tool_pairs(messages)
        # orphaned tool result should be removed
        tool_msg_ids = [m.get("tool_call_id") for m in messages if m.get("role") == "tool"]
        assert "tc_orphan" not in tool_msg_ids
        assert "tc_1" in tool_msg_ids

    def test_inserts_stub_results_for_missing_tool_calls(self):
        """Test stub results are inserted for tool_calls without matching results."""
        from app.services.agent.loop import _fix_tool_pairs

        messages = [
            {"role": "system", "content": "system"},
            {"role": "assistant", "content": "", "tool_calls": [
                {"id": "tc_1", "function": {"name": "backtest"}},
            ]},
            {"role": "assistant", "content": "final answer"},
        ]
        _fix_tool_pairs(messages)
        # A stub result for tc_1 should be inserted
        tool_msgs = [m for m in messages if m.get("role") == "tool"]
        assert len(tool_msgs) == 1
        assert tool_msgs[0]["tool_call_id"] == "tc_1"
        assert "see summary" in tool_msgs[0]["content"]


class TestIsToolSuccess:
    """Tests for _is_tool_success helper."""

    def test_success_result(self):
        """Test non-error JSON result is success."""
        from app.services.agent.loop import _is_tool_success

        assert _is_tool_success(json.dumps({"status": "ok", "data": 1})) is True

    def test_error_result(self):
        """Test error JSON result is not success."""
        from app.services.agent.loop import _is_tool_success

        assert _is_tool_success(json.dumps({"status": "error", "error": "bad"})) is False

    def test_non_json_result(self):
        """Test non-JSON result defaults to success."""
        from app.services.agent.loop import _is_tool_success

        assert _is_tool_success("plain text response") is True


class TestNormalizeToolRunDir:
    """Tests for _normalize_tool_run_dir helper."""

    def test_sets_run_dir_from_memory(self):
        """Test that missing run_dir is filled from memory."""
        from app.services.agent.loop import _normalize_tool_run_dir

        args = {"action": "run"}
        normalized = _normalize_tool_run_dir(args, "/tmp/run_dir")
        assert normalized["run_dir"] == "/tmp/run_dir"

    def test_resolves_relative_run_dir(self):
        """Test relative run_dir is resolved against memory run_dir."""
        from app.services.agent.loop import _normalize_tool_run_dir

        args = {"action": "run", "run_dir": "sub_dir"}
        normalized = _normalize_tool_run_dir(args, "/tmp/run_dir")
        assert "/tmp/run_dir" in normalized["run_dir"]
        assert "sub_dir" in normalized["run_dir"]

    def test_absolute_run_dir_unchanged(self):
        """Test absolute run_dir is left unchanged."""
        from app.services.agent.loop import _normalize_tool_run_dir

        args = {"action": "run", "run_dir": "/absolute/path"}
        normalized = _normalize_tool_run_dir(args, "/tmp/run_dir")
        assert normalized["run_dir"] == "/absolute/path"

    def test_no_memory_run_dir(self):
        """Test without memory_run_dir, args are unchanged."""
        from app.services.agent.loop import _normalize_tool_run_dir

        args = {"action": "run"}
        normalized = _normalize_tool_run_dir(args, None)
        assert "run_dir" not in normalized