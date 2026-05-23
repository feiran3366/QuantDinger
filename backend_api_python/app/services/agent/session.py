"""Agent session management: DuckDB-backed CRUD for agent sessions and messages.

Uses DuckDBManager from app.utils.db_duckdb for persistence.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from app.utils.db_duckdb import DuckDBManager

logger = logging.getLogger(__name__)


class SessionService:
    """Agent session CRUD using DuckDB.

    Manages agent conversation sessions and their messages via the
    qd_agent_session and qd_agent_message tables.
    """

    # ── Session CRUD ──

    @staticmethod
    def create_session(
        user_id: int = 1,
        title: str = "",
        model_provider: str = "",
        model_name: str = "",
        system_prompt: str = "",
    ) -> int:
        """Create a new agent session and return its ID.

        Args:
            user_id: Owner user ID.
            title: Session title (often auto-generated from first message).
            model_provider: LLM provider name (e.g. openai, deepseek).
            model_name: LLM model name.
            system_prompt: System prompt text.

        Returns:
            The new session's integer ID.
        """
        DuckDBManager.execute_insert(
            """INSERT INTO qd_agent_session
               (user_id, title, model_provider, model_name, system_prompt)
               VALUES (?, ?, ?, ?, ?)""",
            [user_id, title, model_provider, model_name, system_prompt],
        )
        row = DuckDBManager.execute_one(
            "SELECT id FROM qd_agent_session WHERE user_id = ? ORDER BY id DESC LIMIT 1",
            [user_id],
        )
        return row[0] if row else 0

    @staticmethod
    def get_session(session_id: int) -> Optional[Dict[str, Any]]:
        """Fetch a session by ID.

        Args:
            session_id: Session ID.

        Returns:
            Session dict or None if not found.
        """
        row = DuckDBManager.execute_one(
            "SELECT id, user_id, title, model_provider, model_name, system_prompt, "
            "summary, created_at, updated_at "
            "FROM qd_agent_session WHERE id = ?",
            [session_id],
        )
        if not row:
            return None
        return {
            "id": row[0],
            "user_id": row[1],
            "title": row[2],
            "model_provider": row[3],
            "model_name": row[4],
            "system_prompt": row[5],
            "summary": row[6],
            "created_at": str(row[7]),
            "updated_at": str(row[8]),
        }

    @staticmethod
    def list_sessions(user_id: int = 1, limit: int = 50) -> List[Dict[str, Any]]:
        """List sessions for a user, ordered by most recent first.

        Args:
            user_id: Owner user ID.
            limit: Maximum number of sessions to return.

        Returns:
            List of session dicts.
        """
        rows = DuckDBManager.execute(
            "SELECT id, user_id, title, model_provider, model_name, summary, "
            "created_at, updated_at "
            "FROM qd_agent_session WHERE user_id = ? "
            "ORDER BY updated_at DESC LIMIT ?",
            [user_id, limit],
        )
        return [
            {
                "id": r[0],
                "user_id": r[1],
                "title": r[2],
                "model_provider": r[3],
                "model_name": r[4],
                "summary": r[5],
                "created_at": str(r[6]),
                "updated_at": str(r[7]),
            }
            for r in rows
        ]

    @staticmethod
    def update_session(session_id: int, **fields: Any) -> None:
        """Update specific fields on a session.

        Args:
            session_id: Session ID.
            fields: Key-value pairs to update (title, summary, model_provider, etc).
        """
        allowed = {"title", "summary", "model_provider", "model_name", "system_prompt"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return

        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [session_id]
        DuckDBManager.execute_insert(
            f"UPDATE qd_agent_session SET {set_clause}, updated_at = current_timestamp WHERE id = ?",
            values,
        )

    @staticmethod
    def delete_session(session_id: int) -> None:
        """Delete a session and all its messages.

        Args:
            session_id: Session ID.
        """
        DuckDBManager.execute_insert(
            "DELETE FROM qd_agent_message WHERE session_id = ?",
            [session_id],
        )
        DuckDBManager.execute_insert(
            "DELETE FROM qd_agent_session WHERE id = ?",
            [session_id],
        )

    # ── Message CRUD ──

    @staticmethod
    def add_message(
        session_id: int,
        role: str,
        content: str,
        tool_name: str = "",
        tool_call_id: str = "",
        reasoning: str = "",
        token_count: int = 0,
    ) -> int:
        """Add a message to a session and return its ID.

        Args:
            session_id: Parent session ID.
            role: Message role (system, user, assistant, tool).
            content: Message content text.
            tool_name: Tool name (for tool-role messages).
            tool_call_id: Tool call ID (for tool-role messages).
            reasoning: Reasoning/thinking content.
            token_count: Estimated or reported token count.

        Returns:
            The new message's integer ID.
        """
        DuckDBManager.execute_insert(
            """INSERT INTO qd_agent_message
               (session_id, role, content, tool_name, tool_call_id, reasoning, token_count)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            [session_id, role, content, tool_name, tool_call_id, reasoning, token_count],
        )
        row = DuckDBManager.execute_one(
            "SELECT id FROM qd_agent_message WHERE session_id = ? ORDER BY id DESC LIMIT 1",
            [session_id],
        )
        return row[0] if row else 0

    @staticmethod
    def get_messages(session_id: int, limit: int = 200) -> List[Dict[str, Any]]:
        """Fetch messages for a session, ordered by creation time.

        Args:
            session_id: Session ID.
            limit: Maximum number of messages to return.

        Returns:
            List of message dicts.
        """
        rows = DuckDBManager.execute(
            "SELECT id, session_id, role, content, tool_name, tool_call_id, "
            "reasoning, token_count, created_at "
            "FROM qd_agent_message WHERE session_id = ? "
            "ORDER BY id ASC LIMIT ?",
            [session_id, limit],
        )
        return [
            {
                "id": r[0],
                "session_id": r[1],
                "role": r[2],
                "content": r[3],
                "tool_name": r[4],
                "tool_call_id": r[5],
                "reasoning": r[6],
                "token_count": r[7],
                "created_at": str(r[8]),
            }
            for r in rows
        ]

    @staticmethod
    def get_message_history(session_id: int) -> List[Dict[str, Any]]:
        """Fetch messages formatted as OpenAI-style history for AgentLoop.

        Converts stored messages into the dict format expected by
        ContextBuilder.build_messages() history parameter.

        Args:
            session_id: Session ID.

        Returns:
            List of OpenAI-format message dicts.
        """
        messages = SessionService.get_messages(session_id)
        history: List[Dict[str, Any]] = []
        for msg in messages:
            if msg["role"] == "tool":
                history.append({
                    "role": "tool",
                    "tool_call_id": msg["tool_call_id"],
                    "name": msg["tool_name"],
                    "content": msg["content"],
                })
            elif msg["role"] == "assistant" and msg["tool_call_id"]:
                # Skip -- assistant tool_calls messages are reconstructed from
                # the tool_call_id-linked assistant messages
                continue
            else:
                entry: Dict[str, Any] = {
                    "role": msg["role"],
                    "content": msg["content"],
                }
                if msg["reasoning"]:
                    entry["reasoning_content"] = msg["reasoning"]
                history.append(entry)
        return history