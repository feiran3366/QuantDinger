# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

QuantDinger is a self-hosted quantitative trading platform: AI-assisted research, Python-native strategies, backtesting, and live trading (crypto via CCXT, IBKR stocks, MT5 forex, Alpaca US stocks/ETFs/crypto). Monorepo with a Flask backend, Vue 2 frontend, MCP server, and Docker Compose orchestration.

## Commands

### Docker (primary workflow)

```bash
docker compose up -d --build          # full stack: postgres, redis, backend, frontend
docker compose up -d backend          # rebuild backend only
docker compose build frontend         # rebuild frontend from local ./QuantDinger-Vue/
docker compose logs -f backend        # tail backend logs
```

### Backend (local dev without Docker)

```bash
cd backend_api_python
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp env.example .env                   # edit .env (SECRET_KEY, DATABASE_URL, ADMIN_USER/PASSWORD)
python run.py                         # Flask dev server on :5000 with auto-reload
```

### Backend tests

```bash
cd backend_api_python
pytest tests/ -v                      # all tests
pytest tests/test_strategy_lifecycle.py -v   # single file
pytest tests/ -k "test_health" -v     # by name pattern
```

### Frontend (Vue 2, private source in ./QuantDinger-Vue/)

```bash
cd QuantDinger-Vue
pnpm install
pnpm serve                            # dev server with HMR
pnpm build                            # production build
pnpm lint                             # ESLint
pnpm test:unit                        # Jest unit tests
```

### MCP server

```bash
cd mcp_server
pip install -e ".[dev]"
quantdinger-mcp                       # starts the MCP stdio server
```

### i18n tooling

```bash
node scripts/i18n-diff.js             # show missing translation keys per locale
node scripts/i18n-fill-ai.js --all    # AI-translate all missing keys (needs ANTHROPIC_API_KEY)
```

## Architecture

### Stack

| Layer | Tech | Port |
|-------|------|------|
| Frontend | Vue 2 + Ant Design Vue + ECharts/KlineCharts | 8888 (nginx) |
| Backend | Flask 3 + Gunicorn | 5000 |
| Database | PostgreSQL 16 | 5432 |
| Cache | Redis 7 (LRU, 128 MB) | 6379 |

### Backend structure (`backend_api_python/app/`)

- `config/` — env-driven settings, API key management
- `data_sources/` — exchange/broker adapters with factory pattern (`factory.py` dispatches by source name)
- `data_providers/` — market data fetchers for the global dashboard (crypto, forex, commodities)
- `routes/` — Flask Blueprints, one file per domain (auth, strategy, backtest, indicator, etc.)
- `services/` — business logic layer:
  - `live_trading/` — per-exchange implementations inheriting `BaseLiveTrading` (Binance, OKX, Bybit, Bitget, IBKR, Alpaca, etc.) with `factory.py`
  - `fast_analysis.py` — single-call AI analysis with memory and calibration
  - `strategy.py` / `strategy_lifecycle.py` / `strategy_script_runtime.py` — strategy CRUD, thread-based executor, auto-restore
  - `pending_order_worker.py` — background worker polling queued orders
  - `portfolio_monitor.py` — background portfolio tracking
- `utils/` — PostgreSQL helpers (raw SQL, connection pooling), auth decorators, caching, logger

### Frontend structure (`QuantDinger-Vue/src/`)

- `api/` — Axios service modules (one per backend domain)
- `views/` — page-level components organized by feature (dashboard, indicator-ide, trading-bot, ai-analysis, portfolio, billing, etc.)
- `store/` — Vuex modules
- `locales/lang/` — i18n files (zh-CN base, 8 languages)
- `router/` — Vue Router config with permission guards

### Key patterns

- **Factory pattern** for data sources and live trading adapters — add new exchanges by implementing the base class and registering in the factory
- **Singleton services** — TradingExecutor and PendingOrderWorker are process-global singletons initialized once at app startup
- **SafeJSONProvider** — custom Flask JSON encoder that sanitizes NaN/Infinity to null and normalizes datetimes to UTC ISO 8601
- **Multi-user isolation** — all user-facing tables include `user_id`; role-based access (admin/manager/user/viewer)
- **Background workers** — strategy executor, pending order worker, portfolio monitor, USDT payment watcher all run as daemon threads started in the app factory

### MCP server (`mcp_server/`)

Thin MCP (Model Context Protocol) gateway that proxies AI agent requests to the backend REST API. Installed as `quantdinger-mcp` CLI entry point. Uses httpx to call the backend.

## Environment

- Backend config lives in `backend_api_python/.env` (copy from `env.example`)
- Project-root `.env` controls Docker Compose variables (ports, image tags, IMAGE_PREFIX for mirror registries)
- `SECRET_KEY` must be set to a non-default value or the container refuses to start
- `PROXY_URL` in backend .env is required for CCXT exchange calls from China/Docker

## Database

- Schema defined in `backend_api_python/migrations/init.sql` (auto-applied by Docker entrypoint)
- Raw SQL via psycopg2 connection pool (no ORM)
- Migrations are manual SQL files — no Alembic

## Deployment

- `docker-compose.yml` — builds backend locally, pulls frontend from GHCR
- `docker-compose.ghcr.yml` — pulls both from GHCR (zero-clone deploy)
- Frontend image tag resolution: `FRONTEND_TAG` → `IMAGE_TAG` → `latest`
- Railway support via `backend_api_python/railway.json` and `mcp_server/railway.json`
