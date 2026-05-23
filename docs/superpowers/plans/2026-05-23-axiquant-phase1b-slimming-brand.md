# Phase 1B: Crypto Slimming + Brand Renaming Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remove all crypto exchange/business code from Axi Quant backend, then rename all Axi Quant identifiers to Axi Quant across the entire project.

**Architecture:** Two-phase execution — first delete crypto files and edit references out of remaining files, then batch-rename brand identifiers. Crypto removal first avoids wasting effort renaming files that will be deleted.

**Tech Stack:** Python (Flask backend), Vue 2 (frontend), DuckDB (database), MCP server (Python)

**Prerequisite:** Phase 1A (DuckDB migration) is complete on branch `feat/phase1a-duckdb-migration`.

---

## Task 1: Delete Crypto Exchange Adapters + Service Directories

**Files:**
- Delete: `backend_api_python/app/services/live_trading/binance.py`
- Delete: `backend_api_python/app/services/live_trading/binance_spot.py`
- Delete: `backend_api_python/app/services/live_trading/okx.py`
- Delete: `backend_api_python/app/services/live_trading/bybit.py`
- Delete: `backend_api_python/app/services/live_trading/bitget.py`
- Delete: `backend_api_python/app/services/live_trading/bitget_spot.py`
- Delete: `backend_api_python/app/services/live_trading/coinbase_exchange.py`
- Delete: `backend_api_python/app/services/live_trading/kraken.py`
- Delete: `backend_api_python/app/services/live_trading/kraken_futures.py`
- Delete: `backend_api_python/app/services/live_trading/kucoin.py`
- Delete: `backend_api_python/app/services/live_trading/gate.py`
- Delete: `backend_api_python/app/services/live_trading/deepcoin.py`
- Delete: `backend_api_python/app/services/live_trading/htx.py`
- Delete: `backend_api_python/app/services/live_trading/htx_v5.py`
- Delete: `backend_api_python/app/services/live_trading/symbols.py` (crypto symbol normalization)
- Delete: `backend_api_python/app/services/live_trading/records.py` (crypto trade DB helpers)
- Delete: `backend_api_python/app/services/live_trading/execution.py` (crypto order dispatch)
- Delete: `backend_api_python/app/services/usdt_payment/` (entire directory: __init__.py, chains.py, service.py, watchers/)
- Delete: `backend_api_python/app/services/usdt_payment_service.py` (backward-compat shim)
- Delete: `backend_api_python/app/services/alpaca_trading/` (entire directory: __init__.py, client.py, symbols.py)
- Delete: `backend_api_python/app/services/ibkr_trading/` (entire directory: __init__.py, client.py, symbols.py)
- Delete: `backend_api_python/app/services/mt5_trading/` (entire directory: __init__.py, client.py, symbols.py)
- Delete: `backend_api_python/app/data_sources/crypto.py`
- Delete: `backend_api_python/app/data_providers/crypto.py`
- Delete: `backend_api_python/app/routes/alpaca.py`
- Delete: `backend_api_python/app/routes/ibkr.py`
- Delete: `backend_api_python/app/routes/mt5.py`
- Delete: `backend_api_python/app/routes/quick_trade.py` (crypto-only)
- Delete: `backend_api_python/tests/test_crypto_live_kline_scope.py`
- Delete: `backend_api_python/tests/test_crypto_timeframe_resample.py`
- Delete: `backend_api_python/tests/test_htx_v5.py`
- Delete: `backend_api_python/tests/test_usdt_payment_chains.py`
- Delete: `backend_api_python/tests/test_usdt_payment_evm_watcher.py`
- Delete: `backend_api_python/tests/test_usdt_payment_idempotency.py`
- Delete: `backend_api_python/tests/test_usdt_payment_solana_watcher.py`

- [ ] **Step 1: Delete all crypto exchange adapter files**

```bash
cd backend_api_python
rm app/services/live_trading/binance.py app/services/live_trading/binance_spot.py \
   app/services/live_trading/okx.py app/services/live_trading/bybit.py \
   app/services/live_trading/bitget.py app/services/live_trading/bitget_spot.py \
   app/services/live_trading/coinbase_exchange.py app/services/live_trading/kraken.py \
   app/services/live_trading/kraken_futures.py app/services/live_trading/kucoin.py \
   app/services/live_trading/gate.py app/services/live_trading/deepcoin.py \
   app/services/live_trading/htx.py app/services/live_trading/htx_v5.py
```

- [ ] **Step 2: Delete crypto support files**

```bash
rm app/services/live_trading/symbols.py app/services/live_trading/records.py \
   app/services/live_trading/execution.py
```

- [ ] **Step 3: Delete entire crypto service directories**

```bash
rm -rf app/services/usdt_payment/ app/services/usdt_payment_service.py \
       app/services/alpaca_trading/ app/services/ibkr_trading/ app/services/mt5_trading/
```

- [ ] **Step 4: Delete crypto data source/provider files**

```bash
rm app/data_sources/crypto.py app/data_providers/crypto.py
```

- [ ] **Step 5: Delete crypto-only route files**

```bash
rm app/routes/alpaca.py app/routes/ibkr.py app/routes/mt5.py app/routes/quick_trade.py
```

- [ ] **Step 6: Delete crypto-only test files**

```bash
rm tests/test_crypto_live_kline_scope.py tests/test_crypto_timeframe_resample.py \
   tests/test_htx_v5.py tests/test_usdt_payment_chains.py \
   tests/test_usdt_payment_evm_watcher.py tests/test_usdt_payment_idempotency.py \
   tests/test_usdt_payment_solana_watcher.py
```

- [ ] **Step 7: Verify no import errors from deleted files**

Run: `source .venv/bin/activate && python -c "from app import create_app; app = create_app()"`
Expected: App creates successfully (may have import warnings, should not crash)

- [ ] **Step 8: Commit**

```bash
git add -A backend_api_python/
git commit -m "feat: remove crypto exchange adapters, usdt payment, alpaca/ibkr/mt5 trading services and routes"
```

---

## Task 2: Edit Backend Files to Strip Crypto References

**Files:**
- Modify: `backend_api_python/app/services/live_trading/factory.py` — remove crypto client dispatch, keep only base structure
- Modify: `backend_api_python/app/data_sources/factory.py` — remove Crypto market alias and dispatch
- Modify: `backend_api_python/app/routes/__init__.py` — remove alpaca_bp, ibkr_bp, mt5_bp, quick_trade_bp registrations
- Modify: `backend_api_python/app/__init__.py` — remove start_usdt_order_worker() function and its call
- Modify: `backend_api_python/app/routes/billing.py` — remove USDT payment endpoints
- Modify: `backend_api_python/app/routes/dashboard.py` — remove crypto price import and dashboard section
- Modify: `backend_api_python/app/routes/market.py` — remove 'Crypto' from VALID_MARKETS
- Modify: `backend_api_python/app/routes/settings.py` — remove USDT_PAY config entries
- Modify: `backend_api_python/app/routes/policy.py` — remove crypto exchanges from BROKER_MARKET_MATRIX
- Modify: `backend_api_python/app/config/data_sources.py` — remove CCXTConfig class
- Modify: `backend_api_python/app/services/broker_market_policy.py` — remove crypto exchanges and validation
- Modify: `backend_api_python/app/services/pending_order_worker.py` — remove crypto execution branches
- Modify: `backend_api_python/app/services/strategy_lifecycle.py` — remove crypto error strings
- Modify: `backend_api_python/app/services/market_data_collector.py` — remove crypto metric methods
- Modify: `backend_api_python/app/services/symbol_name.py` — remove normalize_crypto_symbol()
- Modify: `backend_api_python/app/services/ai_bot_symbol_detect.py` — remove _regex_crypto_pair()

- [ ] **Step 1: Edit live_trading/factory.py — strip crypto dispatch**

Read the file. Remove all crypto client imports (BinanceFuturesClient, BinanceSpotClient, OkxClient, etc.) and their `create_client()` dispatch blocks. Remove `query_fee_rate()` method. Keep `create_ibkr_client`, `create_mt5_client`, `create_alpaca_client` functions IF they are still needed by other code (but they may be removable too since the ibkr/alpaca/mt5 directories were deleted). Actually, since we deleted the alpaca/ibkr/mt5 client directories in Task 1, ALL lazy-import functions must also be removed. The factory.py should become a minimal stub that only imports BaseLiveTrading from base.py for future simulated trading use.

After editing, factory.py should look like:
```python
"""Live trading client factory — slimmed for Axi Quant (crypto removed)."""
from app.services.live_trading.base import BaseRestClient

# Crypto and broker adapters removed. Factory preserved for future
# simulated trading adapters that will inherit from BaseRestClient.
```

- [ ] **Step 2: Edit data_sources/factory.py — remove Crypto market**

Remove `"Crypto"` from `_MARKET_ALIASES` and `_CANONICAL_MARKETS`. Remove the `market == 'Crypto'` branch in `_create_source()`. Remove `exchange_id`/`market_type` params from docstrings. Keep all non-crypto sources (Finnhub, Tiingo, YFinance, Akshare, Moex).

- [ ] **Step 3: Edit routes/__init__.py — remove crypto/broker blueprint registrations**

Remove imports and registrations of `alpaca_bp`, `ibkr_bp`, `mt5_bp`, `quick_trade_bp`. Keep all other blueprint registrations.

- [ ] **Step 4: Edit app/__init__.py — remove usdt_order_worker startup**

Remove `start_usdt_order_worker()` function definition and its call in `create_app()`. Remove `from app.services.usdt_payment_service import get_usdt_payment_service` import if present.

- [ ] **Step 5: Edit routes/billing.py — remove USDT payment endpoints**

Remove `from app.services.usdt_payment_service import get_usdt_payment_service`. Remove all USDT payment endpoint handlers (`/usdt/create`, `/usdt/check`, etc.). Keep general billing endpoints (`/plans`, `/purchase`).

- [ ] **Step 6: Edit routes/dashboard.py — remove crypto price section**

Remove `from app.data_providers.crypto import fetch_crypto_prices` import. Remove any dashboard section that renders crypto prices.

- [ ] **Step 7: Edit routes/market.py — remove Crypto from VALID_MARKETS**

Remove `'Crypto'` from `VALID_MARKETS` set/list. Remove any crypto-specific route handlers.

- [ ] **Step 8: Edit routes/settings.py — remove USDT_PAY config**

Remove all USDT_PAY config entries (wallet address, chain type, etc.). Remove usdt_payment_service references from reload guard.

- [ ] **Step 9: Edit config/data_sources.py — remove CCXTConfig**

Remove the `CCXTConfig` class (lines ~102-152). Keep all other config classes (Finnhub, Tiingo, YFinance, Akshare).

- [ ] **Step 10: Edit broker_market_policy.py — remove crypto exchanges**

Remove all crypto exchanges from `CRYPTO_EXCHANGES` set. Remove Alpaca's `"Crypto"` entry. Remove crypto-specific validation rules (rules 5-6).

- [ ] **Step 11: Edit remaining service files**

- `pending_order_worker.py`: Remove crypto exchange imports and execution branches (`_execute_binance_order`, `_execute_okx_order`, etc.)
- `strategy_lifecycle.py`: Remove crypto-specific error strings ("binance http 401", "okx http 401")
- `market_data_collector.py`: Remove `_crypto_metric_cache`, `_get_crypto_info`, `_get_crypto_factors`, etc.
- `symbol_name.py`: Remove `normalize_crypto_symbol()` and `_COMMON_QUOTE_CURRENCIES`
- `ai_bot_symbol_detect.py`: Remove `_regex_crypto_pair()` and crypto detection branch
- `routes/policy.py`: Remove crypto exchanges from BROKER_MARKET_MATRIX

- [ ] **Step 12: Verify app still starts without import errors**

Run: `source .venv/bin/activate && python -c "from app import create_app; app = create_app()"`
Expected: App creates successfully

- [ ] **Step 13: Run existing tests to verify no breakage**

Run: `source .venv/bin/activate && pytest tests/ -v --timeout=30 -x`
Expected: All non-crypto tests pass (crypto tests were deleted in Task 1)

- [ ] **Step 14: Commit**

```bash
git add -A backend_api_python/
git commit -m "refactor: strip crypto references from factory, routes, services, and config"
```

---

## Task 3: Remove Crypto Tables from DuckDB Schema

**Files:**
- Modify: `backend_api_python/app/utils/db_duckdb.py` — remove crypto-related table DDLs

- [ ] **Step 1: Read db_duckdb.py and identify crypto tables**

Read the file. Identify all crypto-related table CREATE statements:
- `qd_usdt_orders` — USDT payment orders
- Any other crypto-specific tables (crypto price cache tables, exchange account tables, etc.)

- [ ] **Step 2: Remove crypto table DDL from init_schema()**

Delete the CREATE TABLE statements for crypto-related tables. Keep all other tables (qd_users, qd_config, qd_strategies_trading, qd_indicator_codes, etc.). The `qd_` prefix stays unchanged per the spec.

- [ ] **Step 3: Run tests to verify schema still works**

Run: `source .venv/bin/activate && pytest tests/test_duckdb_manager.py tests/test_db_bootstrap.py tests/test_db_adapter.py -v`
Expected: All pass (core tables still exist)

- [ ] **Step 4: Commit**

```bash
git add backend_api_python/app/utils/db_duckdb.py
git commit -m "refactor: remove crypto tables from DuckDB schema"
```

---

## Task 4: Brand Rename — Backend Python Source + Config

**Scope:** Replace all `Axi Quant` → `Axi Quant`, `axiquant` → `axiquant`, `AXIQUANT` → `AXIQUANT` in backend Python files and config files.

**Files:**
- Modify: all `.py` files under `backend_api_python/app/` (routes, services, utils, config, data_sources, data_providers)
- Modify: all `.py` files under `backend_api_python/tests/`
- Modify: `backend_api_python/app/config/settings.py` — default admin username, secret key placeholder
- Modify: `backend_api_python/env.example` — all brand references
- Modify: `backend_api_python/run.py` — brand name strings
- Modify: `backend_api_python/gunicorn_config.py`
- Modify: `backend_api_python/Dockerfile`
- Modify: `backend_api_python/docker-entrypoint.sh`
- Modify: `backend_api_python/start.sh`
- Modify: `backend_api_python/.gitignore`
- Modify: `backend_api_python/README.md`
- Modify: `backend_api_python/migrations/init.sql` — comments only
- Modify: `backend_api_python/migrations/v3_1_0_agent_gateway.sql` — comments

**Replacement rules:**
- `Axi Quant` → `Axi Quant` (product name, title case with space)
- `axiquant` → `axiquant` (lowercase: package names, CLI commands, URLs, usernames, DB names)
- `AXIQUANT` → `AXIQUANT` (env variable prefix, uppercase)
- `axiquant.com` → `axiquant.com` (domain)
- `axiquant-secret-key-change-me` → `axiquant-secret-key-change-me`
- Table prefix `qd_` stays unchanged
- `credential_crypto` (Fernet encryption) stays unchanged — it's not crypto exchange related

- [ ] **Step 1: Batch replace in all backend Python source files**

```bash
cd backend_api_python
# Axi Quant → Axi Quant in .py files (careful with string context)
find app/ tests/ -name "*.py" -exec sed -i '' 's/Axi Quant/Axi Quant/g' {} +

# axiquant → axiquant in .py files (URL-safe lowercase)
find app/ tests/ -name "*.py" -exec sed -i '' 's/axiquant/axiquant/g' {} +

# AXIQUANT → AXIQUANT (env vars)
find app/ tests/ -name "*.py" -exec sed -i '' 's/AXIQUANT/AXIQUANT/g' {} +
```

- [ ] **Step 2: Batch replace in config/build files**

```bash
# env.example
sed -i '' 's/Axi Quant/Axi Quant/g; s/axiquant/axiquant/g; s/AXIQUANT/AXIQUANT/g' env.example

# settings.py (already done in step 1, verify)
# run.py (already done in step 1, verify)

# Shell scripts
sed -i '' 's/Axi Quant/Axi Quant/g; s/axiquant/axiquant/g' docker-entrypoint.sh start.sh

# Dockerfile
sed -i '' 's/Axi Quant/Axi Quant/g; s/axiquant/axiquant/g' Dockerfile

# gunicorn_config.py
sed -i '' 's/Axi Quant/Axi Quant/g' gunicorn_config.py

# .gitignore
sed -i '' 's/axiquant/axiquant/g' .gitignore

# README.md
sed -i '' 's/Axi Quant/Axi Quant/g; s/axiquant/axiquant/g; s/AXIQUANT/AXIQUANT/g' README.md

# Migration SQL files (comments only)
sed -i '' 's/Axi Quant/Axi Quant/g; s/axiquant/axiquant/g' migrations/init.sql migrations/v3_1_0_agent_gateway.sql
```

- [ ] **Step 3: Verify replacements don't break code**

Check that no unintended replacements occurred:
- `credential_crypto` should NOT have been renamed (verify: `grep -r "credential_axiquant" backend_api_python/` should return nothing)
- `qd_` table prefix should be intact (verify: `grep -r "aq_" backend_api_python/app/utils/db_duckdb.py` should return nothing)

Run: `source .venv/bin/activate && python -c "from app import create_app; app = create_app()"`
Expected: App creates successfully

- [ ] **Step 4: Run tests**

Run: `source .venv/bin/activate && pytest tests/ -v --timeout=30`
Expected: All tests pass (may need minor test fixups for renamed env vars)

- [ ] **Step 5: Commit**

```bash
git add -A backend_api_python/
git commit -m "refactor: rename Axi Quant to Axi Quant in backend source and config files"
```

---

## Task 5: Brand Rename — MCP Server Package

**Scope:** Rename the MCP server package from `axiquant_mcp` to `axiquant_mcp`, update all identifiers.

**Files:**
- Rename directory: `mcp_server/src/axiquant_mcp/` → `mcp_server/src/axiquant_mcp/`
- Modify: `mcp_server/pyproject.toml` — package name, CLI entry point, author name
- Modify: `mcp_server/src/axiquant_mcp/__init__.py` — docstring
- Modify: `mcp_server/src/axiquant_mcp/server.py` — all brand references + env vars
- Modify: `mcp_server/README.md` — all brand references
- Modify: `mcp_server/Dockerfile` — CMD and env vars
- Modify: `mcp_server/LICENSE` — copyright
- Modify: `mcp_server/tests/test_transport_resolution.py` — env var names, module refs

**Replacement rules:**
- `axiquant-mcp` → `axiquant-mcp` (CLI command name)
- `axiquant_mcp` → `axiquant_mcp` (Python package name)
- `Axi Quant` → `Axi Quant` (product name)
- `AXIQUANT_*` → `AXIQUANT_*` (env vars)

- [ ] **Step 1: Rename Python package directory**

```bash
cd mcp_server/src
mv axiquant_mcp axiquant_mcp
```

- [ ] **Step 2: Update all files in the renamed package**

```bash
cd mcp_server
# Update __init__.py and server.py
sed -i '' 's/Axi Quant/Axi Quant/g; s/axiquant/axiquant/g; s/AXIQUANT/AXIQUANT/g' src/axiquant_mcp/__init__.py src/axiquant_mcp/server.py
```

- [ ] **Step 3: Update pyproject.toml**

Change:
- `name = "axiquant-mcp"` → `name = "axiquant-mcp"`
- CLI entry point: `axiquant-mcp = "axiquant_mcp.server:main"` → `axiquant-mcp = "axiquant_mcp.server:main"`
- Author name: `Axi Quant` → `Axi Quant`

- [ ] **Step 4: Update Dockerfile, README, LICENSE, tests**

```bash
sed -i '' 's/Axi Quant/Axi Quant/g; s/axiquant/axiquant/g; s/AXIQUANT/AXIQUANT/g' \
  Dockerfile README.md LICENSE
sed -i '' 's/axiquant/axiquant/g; s/AXIQUANT/AXIQUANT/g' tests/test_transport_resolution.py
```

- [ ] **Step 5: Commit**

```bash
git add -A mcp_server/
git commit -m "refactor: rename MCP server package from axiquant_mcp to axiquant_mcp"
```

---

## Task 6: Brand Rename — Frontend Vue Source Files

**Scope:** Replace all Axi Quant identifiers in Vue frontend source files.

**Files:**
- Modify: `AxiQuant-Vue/src/store/modules/brand.js` — brand config keys, social links
- Modify: `AxiQuant-Vue/src/store/modules/policy.js` — policy key name
- Modify: `AxiQuant-Vue/src/api/ai-trading.js` — API paths `/addons/axiquant/` → `/addons/axiquant/`
- Modify: `AxiQuant-Vue/src/utils/request.js` — domain check, cookie
- Modify: `AxiQuant-Vue/src/views/settings/index.vue` — support email
- Modify: `AxiQuant-Vue/src/views/user-manage/index.vue` — export CSV filename
- Modify: `AxiQuant-Vue/src/views/profile/index.vue` — `ref=AXIQUANT` → `ref=AXIQUANT`
- Modify: `AxiQuant-Vue/src/locales/lang/*.js` (all 10 language files) — brand name in UI strings
- Modify: `AxiQuant-Vue/public/index.html` — window title (if it contains Axi Quant)
- Modify: `AxiQuant-Vue/package.json` — project name (if axiquant-vue)

**Replacement rules:**
- `Axi Quant` → `Axi Quant` (UI text, titles)
- `axiquant` → `axiquant` (API paths, package names, social URLs)
- `AXIQUANT` → `AXIQUANT` (ref params)
- `axiquant.com` → `axiquant.com` (domains)
- `qd_` localStorage prefix stays unchanged per spec

- [ ] **Step 1: Batch replace in Vue source files**

```bash
cd AxiQuant-Vue
# All .js, .vue, .json files in src/
find src/ -name "*.js" -o -name "*.vue" -o -name "*.json" | \
  xargs sed -i '' 's/Axi Quant/Axi Quant/g; s/axiquant/axiquant/g; s/AXIQUANT/AXIQUANT/g'
```

- [ ] **Step 2: Update i18n language files specifically**

Verify all 10 locale files under `src/locales/lang/` were updated. The key `fastAnalysis.systemTitle` should now read `'Axi Quant AI'` instead of `'AXIQUANT AI'`.

- [ ] **Step 3: Update public/index.html and package.json**

```bash
sed -i '' 's/Axi Quant/Axi Quant/g; s/axiquant/axiquant/g' public/index.html package.json
```

- [ ] **Step 4: Verify frontend still builds (syntax check)**

Run: `cd AxiQuant-Vue && pnpm lint` (if lint is available)
Expected: No brand-related lint errors

- [ ] **Step 5: Commit**

```bash
git add -A AxiQuant-Vue/
git commit -m "refactor: rename Axi Quant to Axi Quant in frontend Vue source files"
```

---

## Task 7: Brand Rename — Root-Level + Docs + CI + Scripts + Docker

**Scope:** Replace all Axi Quant identifiers in project root files, docs, CI workflows, scripts, and Docker configs.

**Files:**
- Modify: `CLAUDE.md` — project description, commands, architecture section
- Modify: `README.md` — all brand references (~170 occurrences)
- Modify: `CODE_OF_CONDUCT.md` — all brand references
- Modify: `CONTRIBUTING.md` — all brand references
- Modify: `DEVELOPMENT.md` — all brand references
- Modify: `SECURITY.md` — all brand references
- Modify: `TRADEMARKS.md` — all brand references
- Modify: `LICENSE` — copyright line
- Modify: `.gitignore` — brand references
- Modify: `.dockerignore` — brand references
- Modify: `.env.example` — image names, URLs
- Modify: `docker-compose.yml` — all brand references
- Modify: `docker-compose.ghcr.yml` — all brand references
- Modify: `.github/workflows/basic-ci.yml` — brand references
- Modify: `.github/workflows/docker-publish.yml` — image name references
- Modify: `docs/CHANGELOG.md` — all brand references
- Modify: `docs/README_CN.md`, `docs/README_AR.md`, etc. (all 7+ language READMEs)
- Modify: `docs/CLOUD_DEPLOYMENT_CN.md`, `docs/CLOUD_DEPLOYMENT_EN.md`
- Modify: `docs/STRATEGY_DEV_GUIDE.md`, `docs/STRATEGY_DEV_GUIDE_CN.md`
- Modify: `docs/MT5_TRADING_GUIDE_CN.md`, `docs/MT5_TRADING_GUIDE_EN.md` — may remove entirely (MT5 removed)
- Modify: `docs/IBKR_TRADING_GUIDE_EN.md` — may remove entirely (IBKR removed)
- Modify: `docs/OAUTH_CONFIG_CN.md`, `docs/OAUTH_CONFIG_EN.md`
- Modify: `docs/LAUNCH_MATERIALS.md`
- Modify: `docs/FRONTEND_FAST_ANALYSIS.md`
- Modify: `docs/multi-user-setup.md`
- Modify: `docs/NOTIFICATION_*` config docs
- Modify: `docs/agent/` — all agent docs
- Modify: `docs/AXIQUANT_FEATURE_USAGE_LOG_2026-05-15.md` — rename file + update content
- Modify: `scripts/` — all script files (i18n-diff.js, i18n-fill-ai.js, etc.)
- Modify: `.cursor/skills/axiquant-agent-workflow/SKILL.md`

**Special actions:**
- Delete: `docs/MT5_TRADING_GUIDE_CN.md`, `docs/MT5_TRADING_GUIDE_EN.md` (MT5 removed)
- Delete: `docs/IBKR_TRADING_GUIDE_EN.md` (IBKR removed)
- Rename: `docs/AXIQUANT_FEATURE_USAGE_LOG_2026-05-15.md` → `docs/AXIQUANT_FEATURE_USAGE_LOG_2026-05-15.md`

- [ ] **Step 1: Delete removed-broker docs**

```bash
rm docs/MT5_TRADING_GUIDE_CN.md docs/MT5_TRADING_GUIDE_EN.md docs/IBKR_TRADING_GUIDE_EN.md
```

- [ ] **Step 2: Rename feature usage log file**

```bash
mv docs/AXIQUANT_FEATURE_USAGE_LOG_2026-05-15.md docs/AXIQUANT_FEATURE_USAGE_LOG_2026-05-15.md
```

- [ ] **Step 3: Batch replace in root-level files**

```bash
# Root markdown files
sed -i '' 's/Axi Quant/Axi Quant/g; s/axiquant/axiquant/g; s/AXIQUANT/AXIQUANT/g' \
  CLAUDE.md README.md CODE_OF_CONDUCT.md CONTRIBUTING.md DEVELOPMENT.md \
  SECURITY.md TRADEMARKS.md LICENSE .env.example

# Git/Docker configs
sed -i '' 's/Axi Quant/Axi Quant/g; s/axiquant/axiquant/g; s/AXIQUANT/AXIQUANT/g' \
  .gitignore .dockerignore docker-compose.yml docker-compose.ghcr.yml
```

- [ ] **Step 4: Batch replace in docs/ directory**

```bash
find docs/ -type f \( -name "*.md" -o -name "*.json" \) | \
  xargs sed -i '' 's/Axi Quant/Axi Quant/g; s/axiquant/axiquant/g; s/AXIQUANT/AXIQUANT/g'
```

- [ ] **Step 5: Batch replace in CI workflows**

```bash
sed -i '' 's/Axi Quant/AxiQuant/g; s/axiquant/axiquant/g' \
  .github/workflows/basic-ci.yml .github/workflows/docker-publish.yml
```

Note: Use `AxiQuant` (no space) in CI workflow names that reference the repo/directory, since it's a filesystem identifier.

- [ ] **Step 6: Batch replace in scripts/**

```bash
find scripts/ -type f | xargs sed -i '' 's/Axi Quant/Axi Quant/g; s/axiquant/axiquant/g; s/AXIQUANT/AXIQUANT/g'
```

- [ ] **Step 7: Update cursor skills**

```bash
sed -i '' 's/Axi Quant/Axi Quant/g; s/axiquant/axiquant/g; s/AXIQUANT/AXIQUANT/g' \
  .cursor/skills/axiquant-agent-workflow/SKILL.md
# Rename directory if desired (optional)
mv .cursor/skills/axiquant-agent-workflow .cursor/skills/axiquant-agent-workflow
```

- [ ] **Step 8: Commit**

```bash
git add -A
git commit -m "refactor: rename Axi Quant to Axi Quant in root docs, CI, scripts, and configs"
```

---

## Task 8: Final Verification + Cleanup

**Scope:** Run full test suite, verify app health, check for any remaining Axi Quant references, and do final cleanup.

- [ ] **Step 1: Check for remaining Axi Quant references**

```bash
grep -rn "Axi Quant" --include="*.py" --include="*.js" --include="*.vue" --include="*.json" --include="*.md" --include="*.sh" --include="*.yml" --include="*.toml" --include="*.sql" --include="*.cfg" --include="*.txt" --include="*.env*" . | grep -v ".git/" | grep -v "node_modules/" | grep -v ".venv/"
```

Expected: Zero or near-zero results. Any remaining should be in:
- Binary/image files (can't grep) — will be replaced later with actual Axi Quant logos
- `docs/superpowers/specs/` — these are design docs that describe the migration and may intentionally reference the old name for context
- `docs/superpowers/plans/` — same, plan docs reference both names

- [ ] **Step 2: Run backend test suite**

```bash
cd backend_api_python && source .venv/bin/activate && pytest tests/ -v --timeout=30
```

Expected: All tests pass

- [ ] **Step 3: Test app health endpoint**

```bash
cd backend_api_python && source .venv/bin/activate && python -c "
from app import create_app
app = create_app()
with app.test_client() as c:
    r = c.get('/api/health')
    print(r.get_json())
"
```

Expected: Health check returns with `name: 'Axi Quant Python API'`

- [ ] **Step 4: Verify DuckDB schema is clean**

```bash
cd backend_api_python && source .venv/bin/activate && python -c "
from app.utils.db_duckdb import DuckDBManager
import tempfile, os
with tempfile.TemporaryDirectory() as d:
    DuckDBManager.init(os.path.join(d, 'test.duckdb'))
    DuckDBManager.init_schema()
    tables = DuckDBManager.execute('SELECT table_name FROM information_schema.tables WHERE table_schema = \"main\"')
    print([t[0] for t in tables])
"
```

Expected: No crypto-related tables (no `qd_usdt_orders`, etc.)

- [ ] **Step 5: Verify no import crash from removed modules**

```bash
cd backend_api_python && source .venv/bin/activate && python -c "
# Verify removed modules cannot be imported (confirm they're gone)
try:
    from app.services.live_trading.binance import BinanceFuturesClient
    print('ERROR: binance still importable')
except ImportError:
    print('OK: binance removed')
try:
    from app.services.usdt_payment import chains
    print('ERROR: usdt_payment still importable')
except ImportError:
    print('OK: usdt_payment removed')
try:
    from app.data_sources.crypto import CryptoDataSource
    print('ERROR: crypto data source still importable')
except ImportError:
    print('OK: crypto data source removed')
"
```

Expected: All three print "OK: ... removed"

- [ ] **Step 6: Final commit (if any cleanup needed)**

```bash
git add -A
git commit -m "chore: Phase 1B final cleanup and verification"
```

- [ ] **Step 7: Push branch**

```bash
git push -u origin feat/phase1a-duckdb-migration
```