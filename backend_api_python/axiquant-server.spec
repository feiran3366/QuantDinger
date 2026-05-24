# -*- mode: python ; coding: utf-8 -*-
import os
import importlib

backend_dir = os.path.dirname(os.path.abspath(SPEC))

# Resolve akshare data directory from the installed package.
# PyInstaller datas entries must reference the actual installed path.
_akshare_dir = os.path.dirname(importlib.import_module('akshare').__file__)

a = Analysis(
    ['run.py'],
    pathex=[backend_dir],
    binaries=[],
    datas=[
        ('app/services/agent/skills', 'app/services/agent/skills'),
        ('app/data/strategy_templates.json', 'app/data'),
        ('migrations/init.sql', 'migrations'),
        # akshare needs its bundled calendar.json at runtime
        (os.path.join(_akshare_dir, 'file_fold'), 'akshare/file_fold'),
    ],
    hiddenimports=[
        # --- Third-party libraries ---
        'duckdb', 'httpx', 'akshare', 'yfinance',
        'flask', 'gunicorn', 'dotenv',
        'werkzeug', 'werkzeug.serving', 'werkzeug._reloader',
        'jinja2', 'markupsafe',
        'itsdangerous', 'click',
        'bcrypt', 'jwt',
        'requests', 'urllib3',
        'psycopg2',  # still imported by db_postgres adapter (fallback)
        'ccxt',
        'numpy', 'pandas',
        'openai',
        'pydantic',
        'tqdm',
        # NOTE: mootdx, anthropic not in venv; code uses them conditionally so
        # they are excluded from hiddenimports. Install them if needed.
        # --- App top-level packages ---
        'app', 'app.routes', 'app.services', 'app.utils',
        'app.config', 'app.data', 'app.data_sources', 'app.data_providers',
        # --- Route modules (Flask registers blueprints dynamically) ---
        'app.routes.agent', 'app.routes.agent_v1',
        'app.routes.ai_chat', 'app.routes.auth',
        'app.routes.backtest', 'app.routes.billing',
        'app.routes.community', 'app.routes.credentials',
        'app.routes.dashboard', 'app.routes.experiment',
        'app.routes.fast_analysis', 'app.routes.global_market',
        'app.routes.health', 'app.routes.indicator',
        'app.routes.kline', 'app.routes.market',
        'app.routes.policy', 'app.routes.portfolio',
        'app.routes.settings', 'app.routes.sim_trading',
        'app.routes.strategy', 'app.routes.user',
        # --- Agent v1 route sub-modules ---
        'app.routes.agent_v1', 'app.routes.agent_v1._helpers',
        'app.routes.agent_v1.admin', 'app.routes.agent_v1.backtests',
        'app.routes.agent_v1.experiments', 'app.routes.agent_v1.health',
        'app.routes.agent_v1.jobs', 'app.routes.agent_v1.markets',
        'app.routes.agent_v1.portfolio', 'app.routes.agent_v1.quick_trade',
        'app.routes.agent_v1.strategies',
        # --- Config sub-modules ---
        'app.config.settings', 'app.config.api_keys',
        'app.config.data_sources', 'app.config.database',
        # --- Utils sub-modules ---
        'app.utils.db', 'app.utils.db_duckdb', 'app.utils.db_postgres',
        'app.utils.paths', 'app.utils.auth', 'app.utils.agent_auth',
        'app.utils.cache', 'app.utils.logger', 'app.utils.http',
        'app.utils.language', 'app.utils.timeutil',
        'app.utils.safe_exec', 'app.utils.credential_crypto',
        'app.utils.config_loader', 'app.utils.market_visibility',
        'app.utils.agent_jobs', 'app.utils.broker_session',
        'app.utils.local_brokers', 'app.utils.strategy_runtime_logs',
        # --- Data sources (factory pattern — dynamic dispatch) ---
        'app.data_sources.factory', 'app.data_sources.base',
        'app.data_sources.cn_stock', 'app.data_sources.hk_stock',
        'app.data_sources.us_stock', 'app.data_sources.forex',
        'app.data_sources.futures', 'app.data_sources.moex',
        'app.data_sources.tencent', 'app.data_sources.asia_stock_kline',
        'app.data_sources.cn_hk_fundamentals',
        'app.data_sources.cache_manager', 'app.data_sources.circuit_breaker',
        'app.data_sources.rate_limiter', 'app.data_sources.errors',
        # --- Data providers ---
        'app.data_providers.adanos_sentiment', 'app.data_providers.commodities',
        'app.data_providers.forex', 'app.data_providers.heatmap',
        'app.data_providers.indices', 'app.data_providers.news',
        'app.data_providers.opportunities', 'app.data_providers.sentiment',
        # --- Service modules ---
        'app.services.fast_analysis', 'app.services.strategy',
        'app.services.strategy_lifecycle', 'app.services.strategy_script_runtime',
        'app.services.strategy_compiler', 'app.services.strategy_snapshot',
        'app.services.backtest', 'app.services.kline',
        'app.services.billing_service', 'app.services.community_service',
        'app.services.email_service', 'app.services.notification_service',
        'app.services.oauth_service', 'app.services.security_service',
        'app.services.user_service', 'app.services.user_stats_service',
        'app.services.llm', 'app.services.search',
        'app.services.analysis_memory', 'app.services.ai_calibration',
        'app.services.reflection', 'app.services.indicator_code_quality',
        'app.services.indicator_params', 'app.services.indicator_translator',
        'app.services.builtin_indicators', 'app.services.broker_market_policy',
        'app.services.symbol_name', 'app.services.market_data_collector',
        'app.services.signal_notifier', 'app.services.dry_run_deviation',
        'app.services.trading_executor', 'app.services.exchange_execution',
        'app.services.portfolio_monitor', 'app.services.pending_order_worker',
        'app.services.sim_strategy_service', 'app.services.sim_trade_executor',
        'app.services.sim_strategy_executor',
        # --- Agent sub-package ---
        'app.services.agent', 'app.services.agent.tools',
        'app.services.agent.llm', 'app.services.agent.skills',
        'app.services.agent.config', 'app.services.agent.context',
        'app.services.agent.loop', 'app.services.agent.memory',
        'app.services.agent.persistent_memory', 'app.services.agent.session',
        'app.services.agent.state', 'app.services.agent.frontmatter',
        'app.services.agent.progress', 'app.services.agent.trace',
        # --- Agent tools ---
        'app.services.agent.tools.backtest_tool',
        'app.services.agent.tools.compact_tool',
        'app.services.agent.tools.file_tool',
        'app.services.agent.tools.indicator_tool',
        'app.services.agent.tools.load_skill_tool',
        'app.services.agent.tools.market_data_tool',
        'app.services.agent.tools.remember_tool',
        'app.services.agent.tools.strategy_tool',
        'app.services.agent.tools.web_reader_tool',
        'app.services.agent.tools.web_search_tool',
        # --- Data module ---
        'app.data', 'app.data.market_symbols_seed',
        # --- Agent LLM providers ---
        'app.services.agent.providers', 'app.services.agent.providers.chat',
        'app.services.agent.providers.llm',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['matplotlib', 'tkinter', 'PyQt5', 'scipy'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='axiquant-server',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)