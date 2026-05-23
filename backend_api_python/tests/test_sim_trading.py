"""Tests for simulated trading: service CRUD, executor, notification, routes."""
import json
import pytest
from unittest.mock import MagicMock, patch

from app import create_app


@pytest.fixture(scope="module")
def app():
    """Create Flask app with DuckDB for testing."""
    _app = create_app("testing")
    _app.config["TESTING"] = True
    return _app


@pytest.fixture
def client(app):
    """Flask test client."""
    return app.test_client()


@pytest.fixture
def auth_headers(app):
    """Generate valid JWT auth headers for route tests."""
    with app.app_context():
        from app.utils.auth import generate_token
        token = generate_token(user_id=1, username="admin", role="admin")
    return {"Authorization": f"Bearer {token}"}


# ── SimStrategyService ──


class TestSimStrategyCreate:
    def test_create_returns_id(self, app):
        from app.services.sim_strategy_service import SimStrategyService
        with app.app_context():
            sim_id = SimStrategyService.create(
                strategy_name="MACD Test", symbol="600519", exchange="a_share"
            )
            assert sim_id > 0

    def test_create_with_defaults(self, app):
        from app.services.sim_strategy_service import SimStrategyService
        with app.app_context():
            sim_id = SimStrategyService.create(
                strategy_name="Test", symbol="AAPL", exchange="us"
            )
            strategy = SimStrategyService.get(sim_id)
            assert strategy["initial_capital"] == 100000
            assert strategy["position_ratio"] == 0.3
            assert strategy["status"] == "paused"


class TestSimStrategyGet:
    def test_get_existing(self, app):
        from app.services.sim_strategy_service import SimStrategyService
        with app.app_context():
            sim_id = SimStrategyService.create(
                strategy_name="Test", symbol="600519"
            )
            result = SimStrategyService.get(sim_id)
            assert result["symbol"] == "600519"

    def test_get_not_found(self, app):
        from app.services.sim_strategy_service import SimStrategyService
        with app.app_context():
            result = SimStrategyService.get(999999)
            assert result is None


class TestSimStrategyList:
    def test_list_for_user(self, app):
        from app.services.sim_strategy_service import SimStrategyService
        with app.app_context():
            SimStrategyService.create(
                strategy_name="Test1", symbol="600519", user_id=1
            )
            SimStrategyService.create(
                strategy_name="Test2", symbol="AAPL", exchange="us", user_id=1
            )
            strategies = SimStrategyService.list_for_user(user_id=1)
            assert len(strategies) >= 2


class TestSimStrategyUpdate:
    def test_update_status(self, app):
        from app.services.sim_strategy_service import SimStrategyService
        with app.app_context():
            sim_id = SimStrategyService.create(
                strategy_name="Test", symbol="600519"
            )
            SimStrategyService.update_status(sim_id, "running")
            strategy = SimStrategyService.get(sim_id)
            assert strategy["status"] == "running"


class TestSimStrategyDelete:
    def test_delete_removes_strategy(self, app):
        from app.services.sim_strategy_service import SimStrategyService
        with app.app_context():
            sim_id = SimStrategyService.create(
                strategy_name="Test", symbol="600519"
            )
            SimStrategyService.delete(sim_id)
            result = SimStrategyService.get(sim_id)
            assert result is None


# ── SimTradeExecutor ──


class TestCommissionCalculation:
    def test_a_share_buy_commission(self):
        from app.services.sim_trade_executor import SimTradeExecutor
        commission = SimTradeExecutor.calculate_commission(
            "a_share", "buy", 100.0, 100
        )
        assert commission > 0
        # a_share buy: 100*100*0.0003 = 3.0
        assert abs(commission - 3.0) < 0.1

    def test_a_share_sell_with_stamp_duty(self):
        from app.services.sim_trade_executor import SimTradeExecutor
        commission = SimTradeExecutor.calculate_commission(
            "a_share", "sell", 100.0, 100
        )
        # a_share sell: 100*100*0.0003 + 100*100*0.001 = 3 + 10 = 13
        assert commission > 10

    def test_hk_commission(self):
        from app.services.sim_trade_executor import SimTradeExecutor
        commission = SimTradeExecutor.calculate_commission(
            "hk", "buy", 100.0, 100
        )
        assert commission > 0

    def test_us_commission(self):
        from app.services.sim_trade_executor import SimTradeExecutor
        commission = SimTradeExecutor.calculate_commission(
            "us", "buy", 100.0, 100
        )
        # us: max(100*0.005, 1.0) = max(0.5, 1.0) = 1.0
        assert commission >= 1.0


class TestSlippage:
    def test_buy_slippage_increases_price(self):
        from app.services.sim_trade_executor import SimTradeExecutor
        price = SimTradeExecutor.calculate_simulated_price(100.0, "buy", 0.0005)
        assert price > 100.0

    def test_sell_slippage_decreases_price(self):
        from app.services.sim_trade_executor import SimTradeExecutor
        price = SimTradeExecutor.calculate_simulated_price(100.0, "sell", 0.0005)
        assert price < 100.0


class TestSimTradeExecution:
    def test_execute_trade_records_to_db(self, app):
        from app.services.sim_trade_executor import SimTradeExecutor
        from app.services.sim_strategy_service import SimStrategyService
        with app.app_context():
            sim_id = SimStrategyService.create(
                strategy_name="Test", symbol="600519"
            )
            trade_id = SimTradeExecutor.execute_trade(
                sim_strategy_id=sim_id,
                symbol="600519",
                exchange="a_share",
                trade_type="buy",
                price=100.0,
                amount=100,
                signal_type="MACD金叉",
                signal_time="2026-01-01 10:00:00",
            )
            assert trade_id > 0


# ── NotificationService ──


class TestNotificationFormat:
    def test_format_buy_signal(self):
        from app.services.notification_service import NotificationService
        content = NotificationService.format_signal_content(
            "MACD策略", "600519", "buy_signal", 1856.0, 300, 103200.0
        )
        assert "买入" in content
        assert "600519" in content

    def test_format_sell_signal(self):
        from app.services.notification_service import NotificationService
        content = NotificationService.format_signal_content(
            "MACD策略", "600519", "sell_signal", 1900.0, 300, 108000.0
        )
        assert "卖出" in content


class TestNotificationSend:
    @patch("app.services.notification_service.httpx.post")
    def test_wechat_send_success(self, mock_post, app):
        mock_post.return_value = MagicMock(status_code=200, text="ok")
        from app.services.notification_service import NotificationService
        from app.services.sim_strategy_service import SimStrategyService
        with app.app_context():
            sim_id = SimStrategyService.create(
                strategy_name="Test", symbol="600519"
            )
            result = NotificationService.send(
                sim_strategy_id=sim_id,
                signal_type="buy_signal",
                signal_time="2026-01-01",
                content="test",
                channel_config={
                    "type": "wechat",
                    "webhook_url": "https://example.com",
                    "key": "abc",
                },
            )
            assert result["status"] == "sent"

    def test_missing_webhook_url(self):
        from app.services.notification_service import NotificationService
        result = NotificationService._send_wechat({}, "test")
        assert result["status"] == "failed"


# ── SimStrategyExecutor ──


class TestSimStrategyExecutor:
    def test_executor_init(self):
        from app.services.sim_strategy_executor import SimStrategyExecutor
        executor = SimStrategyExecutor()
        assert executor.max_threads > 0
        assert len(executor.running_strategies) == 0

    def test_exchange_to_market_mapping(self):
        from app.services.sim_strategy_executor import SimStrategyExecutor
        executor = SimStrategyExecutor()
        assert executor._exchange_to_market("a_share") == "CNStock"
        assert executor._exchange_to_market("hk") == "HKStock"
        assert executor._exchange_to_market("us") == "USStock"

    def test_get_interval(self):
        from app.services.sim_strategy_executor import SimStrategyExecutor
        executor = SimStrategyExecutor()
        assert executor._get_interval("1min") == 60
        assert executor._get_interval("5min") == 300
        assert executor._get_interval("1d") == 3600


# ── Flask Routes ──


class TestSimTradingRoutes:
    def test_sim_strategy_routes_registered(self, app):
        rules = [r.rule for r in app.url_map.iter_rules()]
        assert any("/api/sim-trading" in r for r in rules)

    def test_list_sim_strategies(self, client, auth_headers):
        resp = client.get(
            "/api/sim-trading/sim-strategies", headers=auth_headers
        )
        assert resp.status_code == 200

    def test_create_sim_strategy(self, client, auth_headers):
        resp = client.post(
            "/api/sim-trading/sim-strategies",
            json={
                "strategy_name": "MACD Test",
                "symbol": "600519",
                "exchange": "a_share",
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["code"] == 1