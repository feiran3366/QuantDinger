"""File tool: combined read/write/list/import for workspace files.

Merged from Vibe-Trading ``read_file_tool.py`` and ``write_file_tool.py``.
Adapted for Axi Quant:
- ``safe_path`` and ``safe_run_dir`` replaced with simpler local helpers
  (no swarm store dependency).
- ``redact_internal_paths`` simplified to a local function.
- Skills and agent source directories adapted to the Axi Quant layout.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

import importlib.util
import sys
from pathlib import Path

# Import BaseTool from the parent-level tools.py via importlib to avoid
# circular import (the sub-package __init__.py shadows the parent module).
_parent_mod_path = Path(__file__).resolve().parent.parent / "tools.py"
_spec = importlib.util.spec_from_file_location("_axiquant_agent_tools_base", str(_parent_mod_path))
_parent_mod = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("_axiquant_agent_tools_base", _parent_mod)
_spec.loader.exec_module(_parent_mod)
BaseTool = _parent_mod.BaseTool

from app.utils.paths import get_agent_runs_dir, get_data_dir

logger = logging.getLogger(__name__)

_OUTPUT_LIMIT = 50_000


def _safe_path(p: str, workdir: Path) -> Path:
    """Resolve ``p`` under ``workdir`` and reject path traversal.

    Args:
        p: Relative or absolute path.
        workdir: Workspace root that ``p`` must stay inside.

    Returns:
        Absolute resolved path inside ``workdir``.

    Raises:
        ValueError: If ``p`` escapes ``workdir`` or uses UNC syntax.
    """
    if p.startswith("\\\\") or p.startswith("//"):
        raise ValueError(f"UNC paths are not allowed: {p!r}")
    base = Path(workdir).resolve()
    resolved = (base / p).resolve()
    try:
        resolved.relative_to(base)
    except ValueError as exc:
        raise ValueError(f"Path {p!r} escapes the workspace root") from exc
    return resolved


def _redact_internal_paths(text: str) -> str:
    """Strip known internal absolute paths from error messages."""
    data_dir = get_data_dir()
    home = str(Path.home().resolve())
    for prefix in sorted([data_dir, home], key=len, reverse=True):
        if prefix in text:
            text = text.replace(prefix, "<redacted>")
    return text


class FileTool(BaseTool):
    """Read, write, list, or import workspace files.

    Combines read and write into one tool with an ``action`` parameter.
    """

    name = "file"
    description = (
        "Read, write, list, or import workspace files. "
        "read: read a file with optional line limit. "
        "write: create or overwrite a file, creating parent dirs. "
        "list: list files in a directory. "
        "import: import a file from outside the workspace into the agent runs dir."
    )
    is_readonly = False
    parameters = {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": ["read", "write", "list", "import"],
                "description": "Action: read, write, list, or import",
            },
            "path": {
                "type": "string",
                "description": "File path relative to run_dir (for read/write/list) or absolute (for import)",
            },
            "content": {
                "type": "string",
                "description": "Content to write (for write action)",
            },
            "limit": {
                "type": "integer",
                "description": "Max number of lines to return (for read action)",
            },
            "source_path": {
                "type": "string",
                "description": "Absolute source path to copy into workspace (for import action)",
            },
        },
        "required": ["action"],
    }
    repeatable = True

    # Default workspace root is the agent runs directory.
    _default_run_dir: Path = Path(get_agent_runs_dir())

    def execute(self, **kwargs: Any) -> str:
        """Execute a file action.

        Args:
            **kwargs: Must include action; other params depend on action.

        Returns:
            JSON string with result or error.
        """
        action = kwargs.get("action", "")
        if action == "read":
            return self._read(kwargs)
        if action == "write":
            return self._write(kwargs)
        if action == "list":
            return self._list(kwargs)
        if action == "import":
            return self._import(kwargs)
        return json.dumps({"status": "error", "error": f"Unknown action: {action}"}, ensure_ascii=False)

    def _resolve_run_dir(self, kwargs: dict) -> Path:
        """Resolve the run directory from kwargs or use the default."""
        run_dir = kwargs.get("run_dir")
        if run_dir:
            resolved = Path(str(run_dir)).expanduser().resolve()
            if not resolved.is_relative_to(self._default_run_dir.resolve()):
                raise ValueError(f"run_dir {run_dir!r} is outside allowed run roots")
            return resolved
        return self._default_run_dir.resolve()

    def _read(self, kwargs: dict) -> str:
        """Read a file from the workspace."""
        file_path = kwargs.get("path", "")
        limit = kwargs.get("limit")

        try:
            run_dir = self._resolve_run_dir(kwargs)
        except ValueError as exc:
            return json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False)

        # Also allow read-only access to skills and agent source directories.
        allowed_roots = [run_dir]
        skills_dir = Path(__file__).resolve().parents[1] / "skills"
        if skills_dir.exists():
            allowed_roots.append(skills_dir.resolve())

        # Strip redundant "skills/" prefix
        paths_to_try = [file_path]
        if file_path.startswith("skills/"):
            paths_to_try.append(file_path[len("skills/"):])

        resolved = None
        for root in allowed_roots:
            for p in paths_to_try:
                try:
                    candidate = _safe_path(p, root)
                    if candidate.exists():
                        resolved = candidate
                        break
                except ValueError:
                    continue
            if resolved:
                break

        if resolved is None:
            return json.dumps(
                {"status": "error", "error": f"File not found or path escapes workspace: {file_path}"},
                ensure_ascii=False,
            )

        try:
            text = resolved.read_text(encoding="utf-8")
            if limit and int(limit) > 0:
                lines = text.splitlines(keepends=True)
                text = "".join(lines[:int(limit)])
            if len(text) > _OUTPUT_LIMIT:
                text = text[:_OUTPUT_LIMIT] + "\n... (truncated)"
            return json.dumps({"status": "ok", "path": str(resolved), "content": text}, ensure_ascii=False)
        except Exception as exc:
            return json.dumps({"status": "error", "error": _redact_internal_paths(str(exc))}, ensure_ascii=False)

    def _write(self, kwargs: dict) -> str:
        """Write content to a file in the workspace."""
        file_path = kwargs.get("path", "")
        content = kwargs.get("content", "")

        if not file_path or not content:
            return json.dumps({"status": "error", "error": "path and content are required for write action"}, ensure_ascii=False)

        try:
            run_dir = self._resolve_run_dir(kwargs)
            resolved = _safe_path(file_path, run_dir)
        except ValueError as exc:
            return json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False)

        try:
            resolved.parent.mkdir(parents=True, exist_ok=True)
            resolved.write_text(content, encoding="utf-8")
            return json.dumps(
                {"status": "ok", "path": str(resolved), "bytes_written": len(content.encode("utf-8"))},
                ensure_ascii=False,
            )
        except Exception as exc:
            return json.dumps({"status": "error", "error": _redact_internal_paths(str(exc))}, ensure_ascii=False)

    def _list(self, kwargs: dict) -> str:
        """List files in a directory."""
        dir_path = kwargs.get("path", "")

        try:
            run_dir = self._resolve_run_dir(kwargs)
            resolved = _safe_path(dir_path or ".", run_dir)
        except ValueError as exc:
            return json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False)

        if not resolved.is_dir():
            return json.dumps({"status": "error", "error": f"Not a directory: {dir_path}"}, ensure_ascii=False)

        try:
            entries = []
            for item in sorted(resolved.iterdir()):
                entries.append({
                    "name": item.name,
                    "type": "dir" if item.is_dir() else "file",
                    "size": item.stat().st_size if item.is_file() else 0,
                })
            return json.dumps({"status": "ok", "path": str(resolved), "entries": entries}, ensure_ascii=False)
        except Exception as exc:
            return json.dumps({"status": "error", "error": _redact_internal_paths(str(exc))}, ensure_ascii=False)

    def _import(self, kwargs: dict) -> str:
        """Import a file from outside the workspace into the agent runs dir."""
        source_path = kwargs.get("source_path", "")
        dest_name = kwargs.get("path", "")

        if not source_path:
            return json.dumps({"status": "error", "error": "source_path is required for import action"}, ensure_ascii=False)

        try:
            src = Path(source_path).expanduser().resolve()
            if not src.exists():
                return json.dumps({"status": "error", "error": f"Source file not found: {source_path}"}, ensure_ascii=False)
            if not src.is_file():
                return json.dumps({"status": "error", "error": f"Source is not a file: {source_path}"}, ensure_ascii=False)

            # Validate source is under an allowed import root
            allowed_import_roots = [
                Path.home().resolve() / ".axiquant",
                Path(get_data_dir()).resolve(),
                Path.cwd().resolve(),
            ]
            src_allowed = any(src.is_relative_to(root) for root in allowed_import_roots if root.exists())
            if not src_allowed:
                return json.dumps(
                    {"status": "error", "error": f"Source path not under allowed import roots: {source_path}"},
                    ensure_ascii=False,
                )

            run_dir = self._resolve_run_dir(kwargs)
            dest = _safe_path(dest_name or src.name, run_dir)
            dest.parent.mkdir(parents=True, exist_ok=True)

            import shutil
            shutil.copy2(str(src), str(dest))
            return json.dumps({"status": "ok", "source": str(src), "dest": str(dest)}, ensure_ascii=False)
        except Exception as exc:
            return json.dumps({"status": "error", "error": _redact_internal_paths(str(exc))}, ensure_ascii=False)