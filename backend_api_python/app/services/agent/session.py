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
        """Create a new agent session and return its ID."""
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
        return row["id"] if row else 0

    @staticmethod
    def get_session(session_id: int) -> Optional[Dict[str, Any]]:
        """Fetch a session by ID."""
        row = DuckDBManager.execute_one(
            "SELECT id, user_id, title, model_provider, model_name, system_prompt, "
            "summary, created_at, updated_at "
            "FROM qd_agent_session WHERE id = ?",
            [session_id],
        )
        if not row:
            return None
        return {
            "id": row["id"],
            "user_id": row["user_id"],
            "title": row["title"],
            "model_provider": row["model_provider"],
            "model_name": row["model_name"],
            "system_prompt": row["system_prompt"],
            "summary": row["summary"],
            "created_at": str(row["created_at"]),
            "updated_at": str(row["updated_at"]),
        }

    @staticmethod
    def list_sessions(user_id: int = 1, limit: int = 50) -> List[Dict[str, Any]]:
        """List sessions for a user, ordered by most recent first."""
        rows = DuckDBManager.execute(
            "SELECT id, user_id, title, model_provider, model_name, summary, "
            "created_at, updated_at "
            "FROM qd_agent_session WHERE user_id = ? "
            "ORDER BY updated_at DESC LIMIT ?",
            [user_id, limit],
        )
        return [
            {
                "id": r["id"],
                "user_id": r["user_id"],
                "title": r["title"],
                "model_provider": r["model_provider"],
                "model_name": r["model_name"],
                "summary": r["summary"],
                "created_at": str(r["created_at"]),
                "updated_at": str(r["updated_at"]),
            }
            for r in rows
        ]

    @staticmethod
    def update_session(session_id: int, **fields: Any) -> None:
        """Update specific fields on a session."""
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
        """Delete a session and all its messages."""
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

        Also bumps the session's updated_at so that the session list
        stays ordered by most-recent activity.
        """
        DuckDBManager.execute_insert(
            """INSERT INTO qd_agent_message
               (session_id, role, content, tool_name, tool_call_id, reasoning, token_count)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            [session_id, role, content, tool_name, tool_call_id, reasoning, token_count],
        )
        # Keep session ordering fresh — last message time = last activity
        DuckDBManager.execute_insert(
            "UPDATE qd_agent_session SET updated_at = current_timestamp WHERE id = ?",
            [session_id],
        )
        row = DuckDBManager.execute_one(
            "SELECT id FROM qd_agent_message WHERE session_id = ? ORDER BY id DESC LIMIT 1",
            [session_id],
        )
        return row["id"] if row else 0

    @staticmethod
    def get_messages(session_id: int, limit: int = 200) -> List[Dict[str, Any]]:
        """Fetch messages for a session, ordered by creation time."""
        rows = DuckDBManager.execute(
            "SELECT id, session_id, role, content, tool_name, tool_call_id, "
            "reasoning, token_count, created_at "
            "FROM qd_agent_message WHERE session_id = ? "
            "ORDER BY id ASC LIMIT ?",
            [session_id, limit],
        )
        return [
            {
                "id": r["id"],
                "session_id": r["session_id"],
                "role": r["role"],
                "content": r["content"],
                "tool_name": r["tool_name"],
                "tool_call_id": r["tool_call_id"],
                "reasoning": r["reasoning"],
                "token_count": r["token_count"],
                "created_at": str(r["created_at"]),
            }
            for r in rows
        ]

    @staticmethod
    def get_message_history(session_id: int) -> List[Dict[str, Any]]:
        """Fetch messages formatted as OpenAI-style history for AgentLoop."""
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