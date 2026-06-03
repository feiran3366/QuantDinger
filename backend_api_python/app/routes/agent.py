"""Agent chat API -- SSE streaming + session management.

Provides:
  - CRUD endpoints for agent conversation sessions (DuckDB-backed)
  - SSE streaming chat endpoint that runs AgentLoop in a background thread
  - LLM provider/model listing endpoint

The SSE chat endpoint uses a queue.Queue as the event bridge:
  1. AgentLoop.run() runs in a background thread and emits events via callback
  2. The callback pushes events into the queue
  3. A Flask generator reads from the queue and yields SSE data lines
  4. A sentinel value signals loop completion to the generator

Event types emitted by AgentLoop:
  - text_delta   -- streaming text chunk from LLM
  - thinking_done -- LLM reasoning/thinking content
  - tool_call    -- tool invocation started
  - tool_progress -- progress event from tool
  - tool_heartbeat -- keepalive tick from HeartbeatTimer
  - tool_result  -- tool execution result
  - compact      -- context compression triggered
"""

from __future__ import annotations

import json
import logging
import os
import queue
import threading
from typing import Any, Dict, Optional

from flask import Blueprint, Response, current_app, jsonify, request, stream_with_context

logger = logging.getLogger(__name__)

agent_bp = Blueprint("agent", __name__)

# ── LLM Provider Info ──
# Mirrors the provider map in app.services.agent.providers.llm._sync_provider_env().
# Model lists are representative defaults -- actual availability depends on env config.

PROVIDER_INFO: list[dict[str, Any]] = [
    {
        "provider": "openai",
        "label": "OpenAI",
        "models": ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "o1", "o3-mini"],
    },
    {
        "provider": "deepseek",
        "label": "DeepSeek",
        "models": ["deepseek-chat", "deepseek-reasoner"],
    },
    {
        "provider": "dashscope",
        "label": "DashScope (Qwen)",
        "models": ["qwen-max", "qwen-plus", "qwen-turbo", "qwen-long"],
    },
    {
        "provider": "ollama",
        "label": "Ollama (local)",
        "models": ["llama3", "mistral", "codellama", "qwen2"],
    },
]


# ── Session Management ──────────────────────────────────────────────────

@agent_bp.route("/sessions", methods=["GET"])
def list_sessions() -> tuple[Response, int]:
    """List all agent sessions for the current user.

    Query params:
      user_id -- owner user ID (default 1)
      limit   -- max sessions to return (default 50)
    """
    from app.services.agent.session import SessionService

    user_id = request.args.get("user_id", 1, type=int)
    limit = request.args.get("limit", 50, type=int)
    sessions = SessionService.list_sessions(user_id=user_id, limit=limit)
    return jsonify({"code": 1, "data": sessions}), 200


@agent_bp.route("/sessions", methods=["POST"])
def create_session() -> tuple[Response, int]:
    """Create a new agent session.

    JSON body:
      user_id        -- owner user ID (default 1)
      title          -- session title (default '')
      model_provider -- LLM provider name (default '')
      model_name     -- LLM model name (default '')
      system_prompt  -- system prompt text (default '')
    """
    from app.services.agent.session import SessionService

    data = request.get_json() or {}
    session_id = SessionService.create_session(
        user_id=data.get("user_id", 1),
        title=data.get("title", ""),
        model_provider=data.get("model_provider", ""),
        model_name=data.get("model_name", ""),
        system_prompt=data.get("system_prompt", ""),
    )
    return jsonify({"code": 1, "data": {"id": session_id}}), 200


@agent_bp.route("/sessions/<int:session_id>", methods=["GET"])
def get_session(session_id: int) -> tuple[Response, int]:
    """Get session detail with messages.

    Query params:
      limit -- max messages to return (default 200)
    """
    from app.services.agent.session import SessionService

    limit = request.args.get("limit", 200, type=int)
    session = SessionService.get_session(session_id)
    if not session:
        return jsonify({"code": 0, "msg": "Session not found"}), 404
    messages = SessionService.get_messages(session_id, limit=limit)
    return jsonify({"code": 1, "data": {"session": session, "messages": messages}}), 200


@agent_bp.route("/sessions/<int:session_id>", methods=["DELETE"])
def delete_session(session_id: int) -> tuple[Response, int]:
    """Delete a session and all its messages."""
    from app.services.agent.session import SessionService

    SessionService.delete_session(session_id)
    return jsonify({"code": 1, "msg": "Deleted"}), 200


@agent_bp.route("/sessions/<int:session_id>", methods=["PATCH"])
def update_session(session_id: int) -> tuple[Response, int]:
    """Update session fields (title, model_provider, model_name, system_prompt).

    JSON body:
      title          -- new session title
      model_provider -- LLM provider name
      model_name     -- LLM model name
      system_prompt  -- system prompt text
    """
    from app.services.agent.session import SessionService

    data = request.get_json() or {}
    allowed = {"title", "model_provider", "model_name", "system_prompt"}
    updates = {k: v for k, v in data.items() if k in allowed and v}

    if not updates:
        return jsonify({"code": 0, "msg": "No valid fields to update"}), 400

    SessionService.update_session(session_id, **updates)
    session = SessionService.get_session(session_id)
    return jsonify({"code": 1, "data": session}), 200


# ── SSE Chat ────────────────────────────────────────────────────────────

_SENTINEL: Optional[dict] = None  # Signal that the loop has finished


@agent_bp.route("/chat", methods=["POST"])
def agent_chat() -> tuple[Response, int]:
    """Stream agent response via Server-Sent Events (SSE).

    The AgentLoop runs in a background daemon thread. Events are pushed
    into a queue.Queue and yielded as SSE ``data: {...}\\n\\n`` lines.

    JSON body:
      session_id    -- required, existing session ID
      message       -- required, user message text
      model_name    -- optional, override LLM model name (env-driven provider)

    SSE event format:
      data: {"type": "text_delta", "data": {"delta": "...", "iter": 1}}
      data: {"type": "tool_call",  "data": {"tool": "...", "arguments": {...}, "iter": 1}}
      data: {"type": "tool_result", "data": {"tool": "...", "status": "ok", ...}}
      data: {"type": "done",       "data": {"status": "success", "content": "...", ...}}
      data: {"type": "error",      "data": {"reason": "..."}}
      data: [DONE]
    """
    data = request.get_json() or {}
    session_id = data.get("session_id")
    user_message = data.get("message", "")
    model_name = data.get("model_name", "")

    if not session_id or not user_message.strip():
        return jsonify({"code": 0, "msg": "session_id and message are required"}), 400

    event_queue: queue.Queue = queue.Queue()

    # Save user message before streaming
    from app.services.agent.session import SessionService
    SessionService.add_message(session_id, "user", user_message)

    def event_callback(event_type: str, event_data: dict) -> None:
        """Push AgentLoop events into the SSE queue."""
        event_queue.put({"type": event_type, "data": event_data})

    def run_loop() -> None:
        """Run AgentLoop in a background thread, push events to queue."""
        try:
            from app.services.agent.loop import AgentLoop
            from app.services.agent.session import SessionService
            from app.services.agent.skills import SkillsLoader
            from app.services.agent.persistent_memory import PersistentMemory
            from app.services.agent.tools import build_registry
            from app.services.agent.providers.chat import ChatLLM
            from app.utils.db_duckdb import DuckDBManager

            registry = build_registry()

            # Read LLM config from qd_config (set via Settings > LLM Config page)
            def _read_config(key: str) -> str:
                row = DuckDBManager.execute_one(
                    "SELECT value FROM qd_config WHERE key = ?", [key]
                )
                return (row.get("value", "") or "") if row else ""

            llm_provider = _read_config("llm_provider") or os.getenv("LLM_PROVIDER", os.getenv("LANGCHAIN_PROVIDER", ""))
            llm_model = _read_config("llm_model") or os.getenv("CUSTOM_MODEL", os.getenv("LANGCHAIN_MODEL_NAME", ""))
            llm_api_key_raw = _read_config("llm_api_key")
            llm_base_url = _read_config("llm_base_url") or os.getenv("CUSTOM_API_URL", os.getenv("OPENAI_BASE_URL", ""))

            # Decrypt API key if encrypted
            llm_api_key = llm_api_key_raw
            if llm_api_key and not llm_api_key.startswith("sk-"):
                try:
                    from app.utils.credential_crypto import decrypt_credential_blob
                    decrypted = decrypt_credential_blob(llm_api_key)
                    if decrypted:
                        llm_api_key = decrypted
                except Exception:
                    pass  # Not encrypted or decryption failed — use as-is

            # Override model from request body if provided
            effective_model = model_name or llm_model

            llm = ChatLLM(
                model_name=effective_model,
                provider=llm_provider,
                api_key=llm_api_key or None,
                base_url=llm_base_url or None,
            )

            memory = PersistentMemory()
            skills_loader = SkillsLoader()

            history = SessionService.get_message_history(session_id)

            loop = AgentLoop(
                registry=registry,
                llm=llm,
                memory=None,
                event_callback=event_callback,
                persistent_memory=memory,
            )

            result = loop.run(user_message, history=history, session_id=str(session_id))

            SessionService.add_message(
                session_id,
                "assistant",
                result.get("content", ""),
                reasoning=result.get("reasoning", ""),
            )

            event_queue.put({"type": "done", "data": result})

        except Exception as exc:
            logger.exception("Agent loop error: %s", exc)
            event_queue.put({"type": "error", "data": {"reason": str(exc)}})
        finally:
            event_queue.put(_SENTINEL)

    # Start loop in background thread
    thread = threading.Thread(target=run_loop, daemon=True)
    thread.start()

    def generate() -> Any:
        """SSE generator: read events from queue and yield SSE lines."""
        while True:
            item = event_queue.get()  # blocks until an event is available
            if item is _SENTINEL:
                yield "data: [DONE]\n\n"
                break
            yield f"data: {json.dumps(item, default=str, ensure_ascii=False)}\n\n"

    response = Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
    return response, 200


# ── Model Config ────────────────────────────────────────────────────────

@agent_bp.route("/models", methods=["GET"])
def list_models() -> tuple[Response, int]:
    """List available LLM model providers and representative models.

    The active provider is determined by the LANGCHAIN_PROVIDER env var.
    This endpoint returns the full provider catalog for UI selection.
    """
    return jsonify({"code": 1, "data": PROVIDER_INFO}), 200