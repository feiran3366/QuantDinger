"""Simulated strategy CRUD service — manages qd_sim_strategy records."""
from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional

from app.utils.db import get_db_connection
from app.utils.db_duckdb import DuckDBManager

logger = logging.getLogger(__name__)


class SimStrategyService:
    """CRUD for simulated trading strategy instances."""

    @staticmethod
    def create(
        user_id: int = 1,
        strategy_name: str = "",
        strategy_id: int = 0,
        indicator_id: int = 0,
        symbol: str = "",
        exchange: str = "a_share",
        initial_capital: float = 100000,
        position_ratio: float = 0.3,
        stop_loss_pct: float = 0.05,
        timeframe: str = "1d",
        notification_config: str = "",
    ) -> int:
        """Create a simulated strategy instance. Returns the new ID."""
        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                "INSERT INTO qd_sim_strategy "
                "(user_id, strategy_name, strategy_id, indicator_id, symbol, exchange, "
                "initial_capital, position_ratio, stop_loss_pct, timeframe, "
                "notification_config, status) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'paused')",
                [user_id, strategy_name, strategy_id, indicator_id, symbol, exchange,
                 initial_capital, position_ratio, stop_loss_pct, timeframe,
                 notification_config],
            )
            sim_id = cur.lastrowid
            db.commit()
            cur.close()
        return sim_id

    @staticmethod
    def get(sim_strategy_id: int) -> Optional[Dict[str, Any]]:
        """Fetch a simulated strategy by ID."""
        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                "SELECT id, user_id, strategy_name, strategy_id, indicator_id, symbol, "
                "exchange, initial_capital, position_ratio, stop_loss_pct, timeframe, "
                "notification_config, status, created_at, started_at, stopped_at "
                "FROM qd_sim_strategy WHERE id = ?",
                [sim_strategy_id],
            )
            row = cur.fetchone()
            cur.close()
        if not row:
            return None
        return {
            "id": row["id"], "user_id": row["user_id"],
            "strategy_name": row["strategy_name"],
            "strategy_id": row["strategy_id"], "indicator_id": row["indicator_id"],
            "symbol": row["symbol"], "exchange": row["exchange"],
            "initial_capital": row["initial_capital"],
            "position_ratio": row["position_ratio"],
            "stop_loss_pct": row["stop_loss_pct"],
            "timeframe": row["timeframe"],
            "notification_config": row["notification_config"],
            "status": row["status"],
            "created_at": str(row["created_at"]),
            "started_at": str(row.get("started_at", "")),
            "stopped_at": str(row.get("stopped_at", "")),
        }

    @staticmethod
    def list_for_user(user_id: int = 1, limit: int = 50) -> List[Dict[str, Any]]:
        """List simulated strategies for a user, ordered by most recent."""
        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                "SELECT id, strategy_name, symbol, exchange, status, "
                "initial_capital, timeframe, created_at "
                "FROM qd_sim_strategy WHERE user_id = ? "
                "ORDER BY id DESC LIMIT ?",
                [user_id, limit],
            )
            rows = cur.fetchall()
            cur.close()
        return [
            {"id": r["id"], "strategy_name": r["strategy_name"],
             "symbol": r["symbol"], "exchange": r["exchange"],
             "status": r["status"], "initial_capital": r["initial_capital"],
             "timeframe": r["timeframe"], "created_at": str(r["created_at"])}
            for r in rows
        ]

    @staticmethod
    def update_status(sim_strategy_id: int, status: str) -> bool:
        """Update strategy status (paused / running / stopped)."""
        with get_db_connection() as db:
            cur = db.cursor()
            cur.execute(
                "UPDATE qd_sim_strategy SET status = ?, updated_at = current_timestamp WHERE id = ?",
                [status, sim_strategy_id],
            )
            db.commit()
            cur.close()
        return True

    @staticmethod
    def delete(sim_strategy_id: int) -> None:
        """Delete a simulated strategy and all related records."""
        DuckDBManager.execute_insert(
            "DELETE FROM qd_signal_notification WHERE sim_strategy_id = ?",
            [sim_strategy_id],
        )
        DuckDBManager.execute_insert(
            "DELETE FROM qd_sim_position_snapshot WHERE sim_strategy_id = ?",
            [sim_strategy_id],
        )
        DuckDBManager.execute_insert(
            "DELETE FROM qd_sim_trade WHERE sim_strategy_id = ?",
            [sim_strategy_id],
        )
        DuckDBManager.execute_insert(
            "DELETE FROM qd_sim_strategy WHERE id = ?",
            [sim_strategy_id],
        )