# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Axi Quant is a self-hosted quantitative trading platform for A-stock/HK-stock/US-stock individual investors: AI-assisted research, simulated trading, Python-native strategies, backtesting. Monorepo with a Flask backend, Vue 3 frontend (AxiQuant-Vue3), MCP server, DuckDB, and Docker Compose orchestration.

## Commands

### Docker (primary workflow)

```bash
docker compose up -d --build          # full stack: postgres, redis, backend, frontend
docker compose up -d backend          # rebuild backend only
docker compose build frontend         # rebuild frontend from local ./AxiQuant-Vue3/
docker compose logs -f backend        # tail backend logs
```

### Backend (local dev without Docker)

```bash
cd backend_api_python
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp env.example .env                   # edit .env (SECRET_KEY, DATABASE_URL, ADMIN_USER/PASSWORD)
python run.py                         # Flask dev server on :5888 with auto-reload
```

### Backend tests

```bash
cd backend_api_python
pytest tests/ -v                      # all tests
pytest tests/test_strategy_lifecycle.py -v   # single file
pytest tests/ -k "test_health" -v     # by name pattern
```

### Frontend (Vue 3, source in ./AxiQuant-Vue3/)

```bash
cd AxiQuant-Vue3
pnpm install
pnpm dev                               # Vite dev server with HMR on :8889
pnpm build                             # production build
pnpm lint                               # ESLint
```

### MCP server

```bash
cd mcp_server
pip install -e ".[dev]"
axiquant-mcp                       # starts the MCP stdio server
```

### i18n tooling

```bash
node scripts/i18n-diff.js             # show missing translation keys per locale
node scripts/i18n-fill-ai.js --all    # AI-translate all missing keys (needs ANTHROPIC_API_KEY)
```

### Electron (desktop app packaging)

```bash
cd electron && pnpm install            # install Electron dependencies
cd electron && pnpm run build          # TypeScript build
cd electron && pnpm run dev            # dev mode (requires Flask running on :5888)
./scripts/electron-dev.sh             # auto-start Flask + Electron
cd electron && pnpm run dist:mac       # build macOS DMG
```

## Architecture

### Stack

| Layer | Tech | Port |
|-------|------|------|
| Frontend | Vue 3 + Ant Design Vue 4 + ECharts + TypeScript | 8888 (nginx) |
| Backend | Flask 3 + Gunicorn | 5888 |
| Database | DuckDB (embedded, single-file) | — |
| Desktop | Electron 33 + electron-builder | — |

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

### Frontend structure (`AxiQuant-Vue/src/`)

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

Thin MCP (Model Context Protocol) gateway that proxies AI agent requests to the backend REST API. Installed as `axiquant-mcp` CLI entry point. Uses httpx to call the backend.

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

## UI Design System

All frontend UI changes MUST follow the design system defined in **DESIGN.md** at the project root. Key mandatory rules:

1. **CSS variables only** — never hardcode color hex values in component styles; always use `var(--color-*)` tokens from `AxiQuant-Vue3/src/assets/theme.css`
2. **Dark fintech theme** — the entire app uses Ant Design Vue's `darkAlgorithm` with gold primary (#F59E0B); never introduce light-mode surfaces or Ant Design blue (#1890ff)
3. **Inter font** — use `var(--font-family)` and the type scale tokens (`--font-size-*`); never add other font families
4. **Financial colors** — profit/loss always use `var(--color-profit)` / `var(--color-loss)`, never raw green/red hex
5. **ECharts dark theme** — all charts use the dark fintech palette (gold series, muted-foreground labels, transparent background); see DESIGN.md for the full theme config
6. **Interaction states** — hover uses `var(--color-hover)`, active/selected uses `var(--color-active)` + `var(--color-active-border)`
7. **Glassmorphism** — only on the header bar (`var(--glass-bg)` + `var(--glass-blur)`); never on cards or content surfaces
8. **Radius** — `borderRadius: 8` everywhere via Ant theme tokens; never mix arbitrary radius values

Before creating or modifying any Vue component's `<style>` section, read DESIGN.md first.
