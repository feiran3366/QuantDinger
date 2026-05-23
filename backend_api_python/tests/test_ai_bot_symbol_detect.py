"""Tests for app.services.ai_bot_symbol_detect.

Crypto detection has been removed. Tests cover Forex and USStock detection.
"""
import pytest

from app.services.ai_bot_symbol_detect import detect_market_and_symbol


class TestForexDetection:
    @pytest.mark.parametrize("prompt,expected", [
        ("请根据XAU最近行情走势帮我做网格交易", ("Forex", "XAU/USD")),
        ("trade gold today", ("Forex", "XAU/USD")),
        ("XAU/USD swing trade", ("Forex", "XAU/USD")),
        ("XAUUSD martingale", ("Forex", "XAU/USD")),
        ("silver bot please", ("Forex", "XAG/USD")),
        ("EUR/USD 趋势跟踪", ("Forex", "EUR/USD")),
        ("EURUSD grid", ("Forex", "EUR/USD")),
        ("USD/JPY trend bot", ("Forex", "USD/JPY")),
        ("GBPJPY 日内", ("Forex", "GBP/JPY")),
        ("AUDUSD long bias", ("Forex", "AUD/USD")),
    ])
    def test_known_forex_pairs(self, prompt, expected):
        assert detect_market_and_symbol(prompt) == expected

    def test_unknown_forex_pair_via_regex(self):
        result = detect_market_and_symbol("USD/ZAR carry trade")
        assert result == ("Forex", "USD/ZAR")

    def test_forex_pair_with_space(self):
        result = detect_market_and_symbol("trade EUR USD intraday")
        assert result is not None
        assert result[0] == "Forex"


class TestUSStockDetection:
    @pytest.mark.parametrize("prompt,expected_symbol", [
        ("TSLA DCA 每周", "TSLA"),
        ("AAPL trend bot", "AAPL"),
        ("Apple stock dca", "AAPL"),
        ("NVDA 趋势策略", "NVDA"),
        ("Nvidia grid bot", "NVDA"),
        ("SPY weekly DCA", "SPY"),
    ])
    def test_known_stock_tickers(self, prompt, expected_symbol):
        result = detect_market_and_symbol(prompt)
        assert result == ("USStock", expected_symbol), f"prompt={prompt!r}"

    def test_unknown_ticker_via_regex(self):
        result = detect_market_and_symbol("PYPL DCA monthly")
        assert result == ("USStock", "PYPL")


class TestPrecedence:
    def test_xau_alone_resolves_forex_not_stock(self):
        assert detect_market_and_symbol("XAU 赋势") == ("Forex", "XAU/USD")


class TestNoMatch:
    @pytest.mark.parametrize("prompt", [
        "",
        "   ",
        "我想做一个机器人",
        "set me up with a trend strategy",
        "请帮我推荐一个策略",
    ])
    def test_no_obvious_symbol_returns_none(self, prompt):
        assert detect_market_and_symbol(prompt) is None

    def test_stop_words_do_not_become_tickers(self):
        assert detect_market_and_symbol("set up a grid bot to buy") is None
        assert detect_market_and_symbol("DCA bot please") is None