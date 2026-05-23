"""Structured agent config: Pydantic models and loading utilities.

Merges essential parts from Vibe-Trading's config/schema.py and config/loader.py.
Keeps only what AgentLoop needs (model selection, provider config).
MCP server config sections are removed since we are not using MCP.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any, Mapping, Optional

from pydantic import BaseModel, ConfigDict, Field, ValidationError

logger = logging.getLogger(__name__)

try:
    import yaml
except ImportError:
    yaml = None  # type: ignore


def _to_camel(name: str) -> str:
    """Convert snake_case names to camelCase aliases.

    Args:
        name: Field name in snake_case form.

    Returns:
        The camelCase alias used for external config compatibility.
    """
    parts = name.split("_")
    return parts[0] + "".join(part.capitalize() for part in parts[1:])


class ConfigBase(BaseModel):
    """Base config model accepting both snake_case and camelCase keys."""

    model_config = ConfigDict(alias_generator=_to_camel, populate_by_name=True, extra="ignore")


class ProviderConfig(ConfigBase):
    """LLM provider configuration.

    Attributes:
        name: Provider name (e.g. openai, deepseek).
        api_key: API key for the provider. When empty, falls back to env var.
        base_url: Optional custom base URL for the provider API.
        model: Default model name for this provider.
    """

    name: str = ""
    api_key: str = ""
    base_url: str = ""
    model: str = ""


class AgentConfig(ConfigBase):
    """Top-level structured agent config.

    Attributes:
        default_model: Default model name for the agent loop.
        default_provider: Default LLM provider name.
        providers: Per-provider configuration overrides.
        max_iterations: Maximum number of loop iterations.
        heartbeat_interval: Seconds between heartbeat ticks while tools run.
    """

    default_model: str = ""
    default_provider: str = ""
    providers: dict[str, ProviderConfig] = Field(default_factory=dict)
    max_iterations: int = Field(default=50, ge=1)
    heartbeat_interval: float = Field(default=3.0, ge=0.5)


class AgentConfigOverride(ConfigBase):
    """Partial top-level config override used for runtime layering."""

    model_config = ConfigDict(
        alias_generator=_to_camel,
        populate_by_name=True,
        extra="ignore",
    )

    default_model: str | None = None
    default_provider: str | None = None
    providers: dict[str, ProviderConfig] | None = None
    max_iterations: int | None = Field(default=None, ge=1)
    heartbeat_interval: float | None = Field(default=None, ge=0.5)


def get_config_path(config_path: Path | None = None) -> Path:
    """Return the config file path.

    Args:
        config_path: Explicit path override. When omitted, looks for
            agent_config.yaml / agent_config.json in the data directory.

    Returns:
        The resolved config file path.
    """
    if config_path is not None:
        return config_path

    from app.utils.paths import get_data_dir
    data_dir = Path(get_data_dir()) / "agent"
    for candidate in ("agent_config.yaml", "agent_config.yml", "agent_config.json"):
        path = data_dir / candidate
        if path.exists():
            return path
    return data_dir / "agent_config.yaml"


def load_agent_config(config_path: Path | None = None) -> AgentConfig:
    """Load structured agent config from disk with safe fallback.

    Args:
        config_path: Optional explicit config path. When omitted, the default
            config discovery path is used.

    Returns:
        The validated agent config. Invalid or unreadable config files fall
        back to ``AgentConfig()``.
    """
    path = get_config_path(config_path)

    if not path.exists():
        return AgentConfig()

    try:
        raw = _read_config_file(path)
        return AgentConfig.model_validate(raw)
    except (OSError, ValueError, ValidationError) as exc:
        logger.warning(
            "Failed to load agent config from %s: %s",
            path,
            type(exc).__name__,
        )
        logger.debug("Agent config load error details: %s", exc)
        return AgentConfig()


def merge_agent_config_overrides(
    config: AgentConfig,
    overrides: Mapping[str, Any] | None,
) -> AgentConfig:
    """Merge runtime overrides on top of a base config.

    Args:
        config: Base agent config loaded from disk or defaults.
        overrides: Runtime overrides, typically from session-level config.

    Returns:
        A new validated config containing the merged result.
    """
    if not overrides:
        return config

    try:
        override_model = AgentConfigOverride.model_validate(dict(overrides))
    except ValidationError as exc:
        logger.warning(
            "Ignoring invalid agent config overrides (%s): %s -- using base config",
            type(exc).__name__,
            [str(e["loc"]) for e in exc.errors()],
        )
        return config

    merged = _merge_dicts(
        config.model_dump(mode="json"),
        override_model.model_dump(mode="json", exclude_unset=True),
    )
    try:
        return AgentConfig.model_validate(merged)
    except ValidationError as exc:
        logger.warning(
            "Ignoring merged agent config overrides after validation failure (%s): %s -- using base config",
            type(exc).__name__,
            [str(e["loc"]) for e in exc.errors()],
        )
        return config


def load_runtime_agent_config(
    config_path: Path | None = None,
    overrides: Mapping[str, Any] | None = None,
) -> AgentConfig:
    """Load disk config and apply runtime overrides.

    Args:
        config_path: Optional explicit config file path.
        overrides: Runtime override mapping applied on top of file-based config.

    Returns:
        The merged runtime config.
    """
    config = load_agent_config(config_path)
    return merge_agent_config_overrides(config, overrides)


def _read_config_file(path: Path) -> dict[str, Any]:
    """Read a supported config file format into a dictionary.

    Args:
        path: Config file path to decode.

    Returns:
        The decoded config object as a dictionary.

    Raises:
        ValueError: If the file format is unsupported, YAML support is
            unavailable, or the decoded payload is not an object.
    """
    suffix = path.suffix.lower()
    text = path.read_text(encoding="utf-8")

    if suffix == ".json":
        data = json.loads(text)
    elif suffix in {".yaml", ".yml"}:
        if yaml is None:
            raise ValueError("YAML config is not available because PyYAML is missing")
        data = yaml.safe_load(text) or {}
    else:
        raise ValueError(f"Unsupported config file format: {suffix or '<none>'}")

    if not isinstance(data, dict):
        raise ValueError("Agent config must decode to a JSON/YAML object")
    return data


def _merge_dicts(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge two plain dictionaries.

    Args:
        base: Base dictionary.
        override: Override dictionary applied on top of ``base``.

    Returns:
        A merged dictionary where nested mappings are merged recursively and
        scalar values from ``override`` replace those in ``base``.
    """
    merged = dict(base)
    for key, value in override.items():
        current = merged.get(key)
        if isinstance(current, dict) and isinstance(value, dict):
            merged[key] = _merge_dicts(current, value)
        else:
            merged[key] = value
    return merged