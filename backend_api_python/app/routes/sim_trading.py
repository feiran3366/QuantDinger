"""Simulated trading API — CRUD for sim strategies, start/stop, statistics."""
import json
from flask import Blueprint, request, jsonify

from app.services.sim_strategy_service import SimStrategyService
from app.utils.auth import login_required
from app.utils.logger import get_logger

logger = get_logger(__name__)
sim_trading_bp = Blueprint('sim_trading', __name__)


@sim_trading_bp.route('/sim-strategies', methods=['GET'])
@login_required
def list_sim_strategies():
    """List simulated strategies for the current user."""
    user_id = request.args.get('user_id', 1, type=int)
    strategies = SimStrategyService.list_for_user(user_id=user_id)
    return jsonify({"code": 1, "data": strategies})


@sim_trading_bp.route('/sim-strategies', methods=['POST'])
@login_required
def create_sim_strategy():
    """Create a new simulated strategy."""
    data = request.get_json() or {}
    notification_config = data.get('notification_config', '')
    if isinstance(notification_config, dict):
        notification_config = json.dumps(notification_config)
    sim_id = SimStrategyService.create(
        user_id=data.get('user_id', 1),
        strategy_name=data.get('strategy_name', ''),
        strategy_id=data.get('strategy_id', 0),
        indicator_id=data.get('indicator_id', 0),
        symbol=data.get('symbol', ''),
        exchange=data.get('exchange', 'a_share'),
        initial_capital=data.get('initial_capital', 100000),
        position_ratio=data.get('position_ratio', 0.3),
        stop_loss_pct=data.get('stop_loss_pct', 0.05),
        timeframe=data.get('timeframe', '1d'),
        notification_config=notification_config,
    )
    return jsonify({"code": 1, "data": {"id": sim_id}})


@sim_trading_bp.route('/sim-strategies/<int:sim_id>', methods=['GET'])
@login_required
def get_sim_strategy(sim_id):
    """Get simulated strategy detail."""
    strategy = SimStrategyService.get(sim_id)
    if not strategy:
        return jsonify({"code": 0, "msg": "Sim strategy not found"}), 404
    return jsonify({"code": 1, "data": strategy})


@sim_trading_bp.route('/sim-strategies/<int:sim_id>', methods=['DELETE'])
@login_required
def delete_sim_strategy(sim_id):
    """Delete a simulated strategy and all its data."""
    SimStrategyService.delete(sim_id)
    return jsonify({"code": 1, "msg": "Deleted"})


@sim_trading_bp.route('/sim-strategies/<int:sim_id>/start', methods=['POST'])
@login_required
def start_sim_strategy(sim_id):
    """Start a simulated strategy (set status to running)."""
    from app import get_sim_strategy_executor
    executor = get_sim_strategy_executor()
    success = executor.start_strategy(sim_id)
    if success:
        return jsonify({"code": 1, "msg": "Sim strategy started"})
    return jsonify({"code": 0, "msg": "Failed to start (already running or max threads reached)"})


@sim_trading_bp.route('/sim-strategies/<int:sim_id>/stop', methods=['POST'])
@login_required
def stop_sim_strategy(sim_id):
    """Stop a simulated strategy."""
    from app import get_sim_strategy_executor
    executor = get_sim_strategy_executor()
    executor.stop_strategy(sim_id)
    SimStrategyService.update_status(sim_id, 'stopped')
    return jsonify({"code": 1, "msg": "Sim strategy stopped"})


@sim_trading_bp.route('/sim-strategies/<int:sim_id>/trades', methods=['GET'])
@login_required
def list_sim_trades(sim_id):
    """List simulated trades for a strategy."""
    from app.utils.db_duckdb import DuckDBManager
    limit = request.args.get('limit', 100, type=int)
    rows = DuckDBManager.execute(
        "SELECT id, sim_strategy_id, symbol, trade_type, price, amount, "
        "signal_type, signal_time, executed_at, commission, slippage_pct, note "
        "FROM qd_sim_trade WHERE sim_strategy_id = ? ORDER BY id DESC LIMIT ?",
        [sim_id, limit],
    )
    trades = [
        {"id": r["id"], "sim_strategy_id": r["sim_strategy_id"], "symbol": r["symbol"],
         "trade_type": r["trade_type"], "price": r["price"], "amount": r["amount"],
         "signal_type": r["signal_type"], "signal_time": str(r["signal_time"]),
         "executed_at": str(r["executed_at"]), "commission": r["commission"],
         "slippage_pct": r["slippage_pct"], "note": r["note"]}
        for r in rows
    ]
    return jsonify({"code": 1, "data": trades})


@sim_trading_bp.route('/sim-strategies/<int:sim_id>/snapshots', methods=['GET'])
@login_required
def list_snapshots(sim_id):
    """List daily position snapshots for a strategy."""
    from app.utils.db_duckdb import DuckDBManager
    rows = DuckDBManager.execute(
        "SELECT id, date, total_value, cash, daily_return_pct, "
        "cumulative_return_pct, max_drawdown_pct, unrealized_pnl "
        "FROM qd_sim_position_snapshot WHERE sim_strategy_id = ? "
        "ORDER BY date ASC",
        [sim_id],
    )
    snapshots = [
        {"id": r["id"], "date": str(r["date"]), "total_value": r["total_value"],
         "cash": r["cash"], "daily_return_pct": r["daily_return_pct"],
         "cumulative_return_pct": r["cumulative_return_pct"],
         "max_drawdown_pct": r["max_drawdown_pct"], "unrealized_pnl": r["unrealized_pnl"]}
        for r in rows
    ]
    return jsonify({"code": 1, "data": snapshots})


@sim_trading_bp.route('/sim-strategies/<int:sim_id>/stats', methods=['GET'])
@login_required
def get_sim_stats(sim_id):
    """Get aggregate statistics for a simulated strategy."""
    from app.utils.db_duckdb import DuckDBManager
    row = DuckDBManager.execute_one(
        "SELECT MAX(cumulative_return_pct) as cum_ret, "
        "MIN(max_drawdown_pct) as max_dd, "
        "AVG(daily_return_pct) / NULLIF(STDDEV(daily_return_pct), 0) * SQRT(252) as sharpe "
        "FROM qd_sim_position_snapshot WHERE sim_strategy_id = ?",
        [sim_id],
    )
    if not row:
        return jsonify({"code": 1, "data": {"cumulative_return_pct": 0, "max_drawdown_pct": 0, "sharpe_ratio": 0}})
    return jsonify({"code": 1, "data": {
        "cumulative_return_pct": row.get("cum_ret") or 0,
        "max_drawdown_pct": row.get("max_dd") or 0,
        "sharpe_ratio": row.get("sharpe") or 0,
    }})