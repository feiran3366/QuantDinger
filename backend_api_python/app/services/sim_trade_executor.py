"""Simulated trade execution: order placement, commission/slippage calculation."""
from __future__ import annotations

import logging
from typing import Any, Dict

from app.utils.db_duckdb import DuckDBManager

logger = logging.getLogger(__name__)


class SimTradeExecutor:
    """Executes simulated trades: calculates price, commission, slippage, records to DuckDB."""

    _DEFAULTS = {
        "a_share": {
            "commission_buy_pct": 0.0003,
            "commission_sell_pct": 0.0003,
            "stamp_duty_pct": 0.001,
            "slippage_pct": 0.0005,
            "lot_size": 100,
        },
        "hk": {
            "commission_pct": 0.002,
            "stamp_duty_pct": 0.001,
            "slippage_pct": 0.001,
            "lot_size": 1,
        },
        "us": {
            "commission_per_share": 0.005,
            "commission_min": 1.0,
            "slippage_pct": 0.0005,
            "lot_size": 1,
        },
    }

    @staticmethod
    def get_exchange_params(exchange: str) -> Dict[str, Any]:
        """Load commission/slippage params from qd_config, falling back to defaults."""
        params = dict(SimTradeExecutor._DEFAULTS.get(exchange, SimTradeExecutor._DEFAULTS["a_share"]))
        config_keys = {
            "a_share": [
                ("sim_commission_a_share_buy", "commission_buy_pct", float),
                ("sim_commission_a_share_sell", "commission_sell_pct", float),
                ("sim_stamp_duty_a_share", "stamp_duty_pct", float),
                ("sim_slippage_a_share", "slippage_pct", float),
            ],
            "hk": [
                ("sim_commission_hk", "commission_pct", float),
                ("sim_stamp_duty_hk", "stamp_duty_pct", float),
                ("sim_slippage_hk", "slippage_pct", float),
            ],
            "us": [
                ("sim_commission_us_per_share", "commission_per_share", float),
                ("sim_commission_us_min", "commission_min", float),
                ("sim_slippage_us", "slippage_pct", float),
            ],
        }
        for config_key, param_name, cast in config_keys.get(exchange, []):
            row = DuckDBManager.execute_one(
                "SELECT value FROM qd_config WHERE key = ?", [config_key]
            )
            if row and row["value"]:
                try:
                    params[param_name] = cast(row["value"])
                except (ValueError, TypeError):
                    pass
        return params

    @staticmethod
    def calculate_commission(
        exchange: str, trade_type: str, price: float, amount: int
    ) -> float:
        """Calculate simulated commission for a trade."""
        params = SimTradeExecutor.get_exchange_params(exchange)
        trade_value = price * amount

        if exchange == "a_share":
            commission_pct = params.get(
                "commission_buy_pct" if trade_type == "buy" else "commission_sell_pct",
                0.0003,
            )
            commission = trade_value * commission_pct
            if trade_type == "sell":
                commission += trade_value * params.get("stamp_duty_pct", 0.001)
            return round(commission, 2)

        elif exchange == "hk":
            commission = trade_value * params.get("commission_pct", 0.002)
            if trade_type == "sell":
                commission += trade_value * params.get("stamp_duty_pct", 0.001)
            return round(commission, 2)

        elif exchange == "us":
            per_share = params.get("commission_per_share", 0.005)
            min_commission = params.get("commission_min", 1.0)
            commission = max(amount * per_share, min_commission)
            return round(commission, 2)

        return round(trade_value * 0.001, 2)

    @staticmethod
    def calculate_simulated_price(
        price: float, trade_type: str, slippage_pct: float
    ) -> float:
        """Apply slippage to the execution price."""
        direction = 1 if trade_type == "buy" else -1
        return round(price * (1 + slippage_pct * direction), 4)

    @staticmethod
    def execute_trade(
        sim_strategy_id: int,
        symbol: str,
        exchange: str,
        trade_type: str,
        price: float,
        amount: int,
        signal_type: str = "",
        signal_time: str = "",
        note: str = "",
    ) -> int:
        """Execute a simulated trade: calculate costs, write to DuckDB. Returns trade ID."""
        params = SimTradeExecutor.get_exchange_params(exchange)
        slippage_pct = params.get("slippage_pct", 0.0005)
        simulated_price = SimTradeExecutor.calculate_simulated_price(
            price, trade_type, slippage_pct
        )
        commission = SimTradeExecutor.calculate_commission(
            exchange, trade_type, simulated_price, amount
        )

        DuckDBManager.execute_insert(
            "INSERT INTO qd_sim_trade "
            "(sim_strategy_id, symbol, trade_type, price, amount, signal_type, "
            "signal_time, commission, slippage_pct, note) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                sim_strategy_id, symbol, trade_type, simulated_price, amount,
                signal_type, signal_time, commission, slippage_pct, note,
            ],
        )
        row = DuckDBManager.execute_one(
            "SELECT id FROM qd_sim_trade "
            "WHERE sim_strategy_id = ? ORDER BY id DESC LIMIT 1",
            [sim_strategy_id],
        )
        return row["id"] if row else 0