# Axi Quant MCP server

[![PyPI](https://img.shields.io/pypi/v/axiquant-mcp?style=flat-square&logo=pypi&logoColor=white)](https://pypi.org/project/axiquant-mcp/)
[![Python](https://img.shields.io/pypi/pyversions/axiquant-mcp?style=flat-square&logo=python&logoColor=white)](https://pypi.org/project/axiquant-mcp/)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg?style=flat-square)](../LICENSE)

Thin Model Context Protocol server that exposes a curated subset of the
Axi Quant Agent Gateway (`/api/agent/v1`) as MCP tools, so AI clients
that support MCP (Cursor, Claude-style desktop apps, OpenClaw, NanoBot, etc.)
can drive Axi Quant without writing custom HTTP code.

This package is an **additive** integration. The Agent Gateway REST API
remains the source of truth.

## What it exposes

Read-class (R) and Backtest-class (B) tools only — no live trading from
MCP. Use the REST `/api/agent/v1/quick-trade/...` endpoints if/when you
explicitly enable trading for an agent.

| Tool | Class | Purpose |
|------|-------|---------|
| `whoami`               | R | Inspect the calling token |
| `list_markets`         | R | Markets the token may query |
| `search_symbols`       | R | Symbols within a market |
| `get_klines`           | R | OHLCV bars |
| `get_price`            | R | Latest price |
| `list_strategies`      | R | Tenant's strategies |
| `get_strategy`         | R | One strategy |
| `submit_backtest`      | B | Queue a backtest |
| `get_job`              | R | Poll a job |
| `regime_detect`        | B | Synchronous regime detection |
| `submit_structured_tune` | B | Queue grid/random tuning |

## Install

From PyPI (recommended — works on any machine without cloning the repo):

```bash
pipx install axiquant-mcp
# or, no install at all (cached on first run):
uvx axiquant-mcp
# or, into a venv:
pip install axiquant-mcp
```

Editable install for hacking on the server itself:

```bash
cd mcp_server
pip install -e .
```

## Run

Configuration is env-only so the same binary works in desktop and cloud.

| Variable | Required | Purpose |
|----------|----------|---------|
| `AXIQUANT_BASE_URL`     | yes | e.g. `http://localhost:8888` |
| `AXIQUANT_AGENT_TOKEN`  | yes | a token issued via `/api/agent/v1/admin/tokens` |
| `AXIQUANT_MCP_TRANSPORT`| no  | `stdio` (default), `sse`, or `streamable-http` |
| `AXIQUANT_MCP_HOST`     | no  | bind host for HTTP transports (default `127.0.0.1`) |
| `AXIQUANT_MCP_PORT`     | no  | bind port for HTTP transports (default `8000`) |
| `AXIQUANT_TIMEOUT_S`    | no  | upstream HTTP timeout (default `60`) |

### stdio (desktop IDEs)

```bash
AXIQUANT_BASE_URL=http://localhost:8888 \
AXIQUANT_AGENT_TOKEN=qd_agent_xxxxx \
axiquant-mcp
```

### SSE / Streamable HTTP (cloud agents, remote IDEs)

```bash
AXIQUANT_BASE_URL=http://localhost:8888 \
AXIQUANT_AGENT_TOKEN=qd_agent_xxxxx \
AXIQUANT_MCP_TRANSPORT=streamable-http \
AXIQUANT_MCP_HOST=0.0.0.0 \
AXIQUANT_MCP_PORT=7800 \
axiquant-mcp
```

The server is then reachable at `http://<host>:7800/`. Use `sse` instead of
`streamable-http` for clients that only support the older SSE transport.

## Wire into a client

### Local stdio client config

```json
{
  "mcpServers": {
    "axiquant": {
      "command": "axiquant-mcp",
      "env": {
        "AXIQUANT_BASE_URL": "http://localhost:8888",
        "AXIQUANT_AGENT_TOKEN": "qd_agent_xxxxxxxx"
      }
    }
  }
}
```

### Remote HTTP client config

For clients that connect to an MCP server over HTTP/SSE rather than spawning
a subprocess, point them at the URL the server is bound to (e.g.
`http://your-host:7800`) and let the client handle protocol negotiation.

Never put production exchange keys or admin JWTs in the MCP config — only
agent tokens, scoped to the capabilities the client actually needs.
