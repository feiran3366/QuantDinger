"""Tests for app.services.broker_market_policy.

Crypto exchanges have been removed. The remaining matrix covers:
  - ibkr: USStock (spot only, long only)
  - mt5: Forex (spot, supports both long/short/both)
  - alpaca: USStock (spot only, long only)
"""
import pytest

from app.services.broker_market_policy import (
    BROKER_MARKETS,
    LONG_ONLY_BROKERS,
    BOT_TYPE_MARKETS,
    LIVE_MARKET_CATEGORIES,
    allowed_bot_types,
    allowed_market_types,
    is_compatible_credential,
    is_long_only_broker,
    list_supported_brokers_for_market,
    to_dict,
    validate_strategy_config,
)


class TestHelpers:
    def test_is_long_only_broker_truthy(self):
        assert is_long_only_broker("ibkr") is True
        assert is_long_only_broker("alpaca") is True
        assert is_long_only_broker("ALPACA") is True

    def test_is_long_only_broker_falsy(self):
        assert is_long_only_broker("mt5") is False
        assert is_long_only_broker("") is False
        assert is_long_only_broker(None) is False

    def test_is_compatible_credential_known(self):
        assert is_compatible_credential("ibkr", "USStock") is True
        assert is_compatible_credential("mt5", "Forex") is True
        assert is_compatible_credential("alpaca", "USStock") is True

    def test_is_compatible_credential_mismatch(self):
        assert is_compatible_credential("ibkr", "Forex") is False
        assert is_compatible_credential("mt5", "USStock") is False
        assert is_compatible_credential("alpaca", "Forex") is False

    def test_allowed_market_types_spot_only(self):
        assert allowed_market_types("ibkr", "USStock") == {"spot"}
        assert allowed_market_types("alpaca", "USStock") == {"spot"}
        assert allowed_market_types("mt5", "Forex") == {"spot"}

    def test_allowed_bot_types_per_market(self):
        assert allowed_bot_types("Forex") == {"grid", "dca", "trend"}
        assert allowed_bot_types("USStock") == {"dca", "trend"}

    def test_list_supported_brokers_for_market(self):
        usstock_brokers = list_supported_brokers_for_market("USStock")
        assert "ibkr" in usstock_brokers
        assert "alpaca" in usstock_brokers
        assert list_supported_brokers_for_market("Forex") == {"mt5"}


class TestValidateLegalCombos:
    @pytest.mark.parametrize("exchange_id,market_category,market_type,trade_direction", [
        ("ibkr", "USStock", "spot", "long"),
        ("alpaca", "USStock", "spot", "long"),
        ("mt5", "Forex", "spot", "long"),
        ("mt5", "Forex", "spot", "short"),
        ("mt5", "Forex", "spot", "both"),
    ])
    def test_valid_strategy_combo_raises_nothing(
        self, exchange_id, market_category, market_type, trade_direction
    ):
        validate_strategy_config(
            exchange_id=exchange_id,
            market_category=market_category,
            market_type=market_type,
            trade_direction=trade_direction,
        )

    def test_signal_mode_does_not_require_exchange(self):
        validate_strategy_config(
            exchange_id=None,
            market_category="Forex",
            market_type="spot",
            trade_direction="long",
            require_exchange=False,
        )


class TestValidateIllegalCombos:
    def test_unknown_market_category(self):
        with pytest.raises(ValueError, match="not supported for live trading"):
            validate_strategy_config(
                exchange_id="ibkr",
                market_category="Crypto",
                market_type="spot",
            )

    def test_missing_exchange_when_required(self):
        with pytest.raises(ValueError, match="exchange_id is required"):
            validate_strategy_config(
                exchange_id="",
                market_category="USStock",
                require_exchange=True,
            )

    def test_unknown_exchange(self):
        with pytest.raises(ValueError, match="Unknown exchange_id"):
            validate_strategy_config(
                exchange_id="binance",
                market_category="USStock",
                market_type="spot",
            )

    def test_ibkr_cannot_trade_forex(self):
        with pytest.raises(ValueError, match="IBKR cannot trade"):
            validate_strategy_config(
                exchange_id="ibkr",
                market_category="Forex",
                market_type="spot",
                trade_direction="long",
            )

    def test_ibkr_short_rejected(self):
        with pytest.raises(ValueError, match="long-only"):
            validate_strategy_config(
                exchange_id="ibkr",
                market_category="USStock",
                market_type="spot",
                trade_direction="short",
            )

    def test_alpaca_short_rejected(self):
        with pytest.raises(ValueError, match="long-only"):
            validate_strategy_config(
                exchange_id="alpaca",
                market_category="USStock",
                market_type="spot",
                trade_direction="both",
            )


class TestBotTypeRules:
    @pytest.mark.parametrize("bot_type,market_category", [
        ("grid", "Forex"),
        ("dca", "USStock"),
        ("dca", "Forex"),
        ("trend", "USStock"),
        ("trend", "Forex"),
    ])
    def test_valid_bot_market_pair(self, bot_type, market_category):
        broker = next(iter(list_supported_brokers_for_market(market_category)))
        mt = next(iter(allowed_market_types(broker, market_category)))
        direction = "long"
        validate_strategy_config(
            exchange_id=broker,
            market_category=market_category,
            market_type=mt,
            trade_direction=direction,
            bot_type=bot_type,
        )

    def test_grid_on_us_stocks_rejected(self):
        with pytest.raises(ValueError, match="bot_type='grid' cannot run"):
            validate_strategy_config(
                exchange_id="ibkr",
                market_category="USStock",
                market_type="spot",
                trade_direction="long",
                bot_type="grid",
            )

    def test_unknown_bot_type_silently_allowed(self):
        # Unknown bot types (e.g. legacy 'martingale') are silently allowed
        # through — only known bot types get strict enforcement.
        validate_strategy_config(
            exchange_id="mt5",
            market_category="Forex",
            market_type="spot",
            trade_direction="long",
            bot_type="martingale",
        )


class TestToDictSnapshot:
    def test_all_top_level_keys_present(self):
        snapshot = to_dict()
        assert set(snapshot.keys()) == {
            "broker_markets",
            "long_only_brokers",
            "bot_type_markets",
            "live_market_categories",
        }

    def test_market_types_serialize_as_sorted_lists(self):
        snapshot = to_dict()
        bm = snapshot["broker_markets"]
        assert isinstance(bm["ibkr"]["USStock"], list)
        assert bm["ibkr"]["USStock"] == ["spot"]

    def test_long_only_brokers_serialized(self):
        assert sorted(to_dict()["long_only_brokers"]) == ["alpaca", "ibkr"]

    def test_bot_type_markets_serialized(self):
        bot_markets = to_dict()["bot_type_markets"]
        assert sorted(bot_markets["grid"]) == ["Forex"]

    def test_live_market_categories_serialized(self):
        assert sorted(to_dict()["live_market_categories"]) == ["Forex", "USStock"]

    def test_matrix_internal_consistency(self):
        for broker in LONG_ONLY_BROKERS:
            assert broker in BROKER_MARKETS
        for bot, markets in BOT_TYPE_MARKETS.items():
            assert markets.issubset(LIVE_MARKET_CATEGORIES)


class TestPolicyEndpoint:
    def test_get_broker_market_returns_full_snapshot(self, client):
        resp = client.get("/api/policy/broker-market")
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["code"] == 1
        data = body["data"]
        assert "broker_markets" in data
        assert "long_only_brokers" in data
        assert "bot_type_markets" in data