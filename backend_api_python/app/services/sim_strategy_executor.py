"""SimStrategyExecutor: daemon thread per sim strategy, polls market data, checks conditions, executes trades."""
from __future__ import annotations

import json
import logging
import os
import threading
import time
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.utils.db_duckdb import DuckDBManager
from app.utils.logger import get_logger

logger = get_logger(__name__)


class SimStrategyExecutor:
    """Manages daemon threads for running simulated strategies."""

    def __init__(self):
        self.running_strategies: Dict[int, threading.Thread] = {}
        self.lock = threading.Lock()
        self.max_threads = int(os.getenv("SIM_STRATEGY_MAX_THREADS", "32"))
        self._last_start_failure: str = ""

    def start_strategy(self, sim_strategy_id: int) -> bool:
        """Start a daemon thread for a simulated strategy."""
        with self.lock:
            if sim_strategy_id in self.running_strategies:
                self._last_start_failure = f"Strategy {sim_strategy_id} already running"
                return False
            if len(self.running_strategies) >= self.max_threads:
                self._last_start_failure = f"Max threads reached ({self.max_threads})"
                return False

            DuckDBManager.execute_insert(
                "UPDATE qd_sim_strategy SET status = 'running', started_at = current_timestamp WHERE id = ?",
                [sim_strategy_id],
            )

            thread = threading.Thread(
                target=self._run_strategy_loop,
                args=(sim_strategy_id,),
                daemon=True,
                name=f"sim-strategy-{sim_strategy_id}",
            )
            self.running_strategies[sim_strategy_id] = thread
            thread.start()
            logger.info("SimStrategyExecutor: started strategy %d", sim_strategy_id)
            return True

    def stop_strategy(self, sim_strategy_id: int) -> None:
        """Stop a running strategy thread."""
        with self.lock:
            if sim_strategy_id not in self.running_strategies:
                return
            DuckDBManager.execute_insert(
                "UPDATE qd_sim_strategy SET status = 'paused' WHERE id = ?",
                [sim_strategy_id],
            )
            del self.running_strategies[sim_strategy_id]
        logger.info("SimStrategyExecutor: stopped strategy %d", sim_strategy_id)

    def _run_strategy_loop(self, sim_strategy_id: int) -> None:
        """Main loop for a single simulated strategy."""
        strategy = self._load_strategy(sim_strategy_id)
        if not strategy:
            logger.error("SimStrategy %d not found, exiting thread", sim_strategy_id)
            return

        logger.info(
            "SimStrategy %d loop started: symbol=%s exchange=%s",
            sim_strategy_id,
            strategy["symbol"],
            strategy["exchange"],
        )

        cash = strategy["initial_capital"]
        positions: Dict[str, int] = {}
        last_snapshot_date: Optional[str] = None

        while True:
            status_row = DuckDBManager.execute_one(
                "SELECT status FROM qd_sim_strategy WHERE id = ?", [sim_strategy_id]
            )
            if not status_row or status_row["status"] != "running":
                logger.info("SimStrategy %d no longer running, exiting loop", sim_strategy_id)
                break

            try:
                if not self._is_trading_hours(strategy["exchange"]):
                    time.sleep(60)
                    continue

                current_price = self._fetch_current_price(strategy)
                if current_price is None or current_price <= 0:
                    logger.warning(
                        "SimStrategy %d: no price data for %s, skipping",
                        sim_strategy_id,
                        strategy["symbol"],
                    )
                    time.sleep(self._get_interval(strategy["timeframe"]))
                    continue

                signals = self._check_conditions(strategy, current_price)

                for signal in signals:
                    from app.services.sim_trade_executor import SimTradeExecutor

                    trade_type = signal["trade_type"]
                    exchange = strategy["exchange"]

                    if trade_type == "buy" and cash > 0:
                        params = SimTradeExecutor.get_exchange_params(exchange)
                        slippage_pct = params.get("slippage_pct", 0.0005)
                        lot_size = params.get("lot_size", 100)
                        sim_price = SimTradeExecutor.calculate_simulated_price(
                            current_price, "buy", slippage_pct
                        )
                        max_shares = (
                            int(cash * strategy["position_ratio"] / sim_price / lot_size) * lot_size
                        )
                        amount = max(max_shares, lot_size)
                        if amount * sim_price > cash:
                            amount = lot_size

                        SimTradeExecutor.execute_trade(
                            sim_strategy_id=sim_strategy_id,
                            symbol=strategy["symbol"],
                            exchange=exchange,
                            trade_type="buy",
                            price=current_price,
                            amount=amount,
                            signal_type=signal["signal_type"],
                            signal_time=datetime.now(timezone.utc).isoformat(),
                        )
                        commission = SimTradeExecutor.calculate_commission(
                            exchange, "buy", sim_price, amount
                        )
                        cash -= (sim_price * amount + commission)
                        positions[strategy["symbol"]] = positions.get(strategy["symbol"], 0) + amount

                    elif trade_type == "sell" and positions.get(strategy["symbol"], 0) > 0:
                        amount = positions[strategy["symbol"]]
                        SimTradeExecutor.execute_trade(
                            sim_strategy_id=sim_strategy_id,
                            symbol=strategy["symbol"],
                            exchange=exchange,
                            trade_type="sell",
                            price=current_price,
                            amount=amount,
                            signal_type=signal["signal_type"],
                            signal_time=datetime.now(timezone.utc).isoformat(),
                        )
                        params = SimTradeExecutor.get_exchange_params(exchange)
                        slippage_pct = params.get("slippage_pct", 0.0005)
                        sim_price = SimTradeExecutor.calculate_simulated_price(
                            current_price, "sell", slippage_pct
                        )
                        commission = SimTradeExecutor.calculate_commission(
                            exchange, "sell", sim_price, amount
                        )
                        cash += (sim_price * amount - commission)
                        positions[strategy["symbol"]] = 0

                    if strategy.get("notification_config"):
                        self._send_notification(
                            strategy,
                            signal,
                            current_price,
                            positions.get(strategy["symbol"], 0),
                            cash + positions.get(strategy["symbol"], 0) * current_price,
                        )

                today = datetime.now().strftime("%Y-%m-%d")
                if self._is_market_close(strategy["exchange"]) and last_snapshot_date != today:
                    total_value = cash + sum(
                        positions.get(s, 0) * current_price
                        for s in positions
                        if positions.get(s, 0) > 0
                    )
                    self._take_daily_snapshot(
                        sim_strategy_id,
                        today,
                        total_value,
                        cash,
                        positions,
                        strategy["initial_capital"],
                    )
                    last_snapshot_date = today

            except Exception as exc:
                logger.error("SimStrategy %d loop error: %s", sim_strategy_id, exc)

            time.sleep(self._get_interval(strategy["timeframe"]))

    def _load_strategy(self, sim_strategy_id: int) -> Optional[Dict[str, Any]]:
        """Load strategy config from DuckDB."""
        row = DuckDBManager.execute_one(
            "SELECT id, user_id, strategy_name, strategy_id, indicator_id, symbol, "
            "exchange, initial_capital, position_ratio, stop_loss_pct, timeframe, "
            "notification_config, status "
            "FROM qd_sim_strategy WHERE id = ?",
            [sim_strategy_id],
        )
        if not row:
            return None
        return {
            "id": row["id"],
            "user_id": row["user_id"],
            "strategy_name": row["strategy_name"],
            "strategy_id": row["strategy_id"],
            "indicator_id": row["indicator_id"],
            "symbol": row["symbol"],
            "exchange": row["exchange"],
            "initial_capital": row["initial_capital"],
            "position_ratio": row["position_ratio"],
            "stop_loss_pct": row["stop_loss_pct"],
            "timeframe": row["timeframe"],
            "notification_config": row["notification_config"] if row["notification_config"] else "",
            "status": row["status"],
        }

    def _fetch_current_price(self, strategy: Dict) -> Optional[float]:
        """Fetch current price from data source."""
        try:
            market = self._exchange_to_market(strategy["exchange"])
            from app.data_sources import DataSourceFactory
            ticker = DataSourceFactory.get_ticker(market, strategy["symbol"])
            if ticker and "price" in ticker:
                return float(ticker["price"])
        except Exception as exc:
            logger.warning("Price fetch failed for %s: %s", strategy["symbol"], exc)
        return None

    def _exchange_to_market(self, exchange: str) -> str:
        """Map exchange name to DataSourceFactory market category."""
        mapping = {"a_share": "CNStock", "hk": "HKStock", "us": "USStock"}
        return mapping.get(exchange, "USStock")

    def _check_conditions(self, strategy: Dict, current_price: float) -> list:
        """Check indicator conditions and return signal list. Placeholder for now."""
        return []

    def _is_trading_hours(self, exchange: str) -> bool:
        """Check if current time is within trading hours for the exchange."""
        now = datetime.now()
        hour = now.hour
        if exchange == "a_share":
            return (9 <= hour <= 11) or (13 <= hour <= 15)
        elif exchange == "hk":
            return 9 <= hour <= 16
        elif exchange == "us":
            return hour >= 21 or hour <= 4
        return True

    def _is_market_close(self, exchange: str) -> bool:
        """Check if the market has just closed (for snapshot timing)."""
        now = datetime.now()
        hour = now.hour
        minute = now.minute
        if exchange == "a_share":
            return hour == 15 and minute >= 0
        elif exchange == "hk":
            return hour == 16 and minute >= 0
        elif exchange == "us":
            return hour == 4 and minute >= 0
        return False

    def _get_interval(self, timeframe: str) -> float:
        """Map timeframe to polling interval in seconds."""
        mapping = {"1min": 60, "5min": 300, "15min": 900, "1h": 3600, "1d": 3600}
        return mapping.get(timeframe, 60)

    def _send_notification(
        self,
        strategy: Dict,
        signal: Dict,
        price: float,
        position_amount: int,
        total_value: float,
    ) -> None:
        """Send push notification for a signal."""
        try:
            from app.services.notification_service import NotificationService

            config = json.loads(strategy.get("notification_config", "{}"))
            if not config or not config.get("enabled", True):
                return
            channels = config.get("channels", [])
            signal_type = "buy_signal" if signal["trade_type"] == "buy" else "sell_signal"
            content = NotificationService.format_signal_content(
                strategy["strategy_name"],
                strategy["symbol"],
                signal_type,
                price,
                position_amount,
                total_value,
            )
            for channel_conf in channels:
                NotificationService.send(
                    sim_strategy_id=strategy["id"],
                    signal_type=signal_type,
                    signal_time=datetime.now(timezone.utc).isoformat(),
                    content=content,
                    channel_config=channel_conf,
                )
        except Exception as exc:
            logger.warning("Notification send error: %s", exc)

    def _take_daily_snapshot(
        self,
        sim_strategy_id: int,
        date: str,
        total_value: float,
        cash: float,
        positions: Dict[str, int],
        initial_capital: float,
    ) -> None:
        """Compute and record a daily position snapshot."""
        cumulative_return_pct = (total_value - initial_capital) / initial_capital * 100

        dd_row = DuckDBManager.execute_one(
            "SELECT MIN(max_drawdown_pct) FROM qd_sim_position_snapshot WHERE sim_strategy_id = ?",
            [sim_strategy_id],
        )
        max_dd_so_far = dd_row[0] if dd_row and dd_row[0] else 0

        peak_row = DuckDBManager.execute_one(
            "SELECT MAX(total_value) FROM qd_sim_position_snapshot WHERE sim_strategy_id = ?",
            [sim_strategy_id],
        )
        peak = peak_row[0] if peak_row and peak_row[0] else initial_capital
        current_dd = (peak - total_value) / peak * 100 if peak > 0 else 0
        max_drawdown_pct = min(max_dd_so_far, current_dd)

        positions_json = json.dumps(
            [{"symbol": s, "amount": a} for s, a in positions.items() if a > 0]
        )

        prev_row = DuckDBManager.execute_one(
            "SELECT total_value FROM qd_sim_position_snapshot "
            "WHERE sim_strategy_id = ? ORDER BY date DESC LIMIT 1",
            [sim_strategy_id],
        )
        prev_total = prev_row[0] if prev_row and prev_row[0] else initial_capital
        daily_return_pct = (total_value - prev_total) / prev_total * 100 if prev_total > 0 else 0
        unrealized_pnl = total_value - initial_capital

        DuckDBManager.execute_insert(
            "INSERT INTO qd_sim_position_snapshot "
            "(sim_strategy_id, date, total_value, cash, positions_json, "
            "daily_return_pct, cumulative_return_pct, max_drawdown_pct, unrealized_pnl) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                sim_strategy_id,
                date,
                total_value,
                cash,
                positions_json,
                daily_return_pct,
                cumulative_return_pct,
                max_drawdown_pct,
                unrealized_pnl,
            ],
        )
        logger.info(
            "SimStrategy %d: daily snapshot recorded for %s, value=%.2f, cum_ret=%.2f%%",
            sim_strategy_id,
            date,
            total_value,
            cumulative_return_pct,
        )