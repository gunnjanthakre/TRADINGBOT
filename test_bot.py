"""
test_bot.py – Offline tests for validators, OrderRequest building, and CLI arg parsing.
Run with: python test_bot.py
No API credentials or network connection required.
"""

import sys
import unittest

sys.path.insert(0, ".")

from bot.validators import (
    validate_symbol, validate_side, validate_order_type,
    validate_quantity, validate_price, validate_stop_price,
)
from bot.orders import OrderManager
from bot.client import BinanceClient


class TestValidators(unittest.TestCase):

    # --- symbol ---
    def test_symbol_uppercased(self):
        self.assertEqual(validate_symbol("btcusdt"), "BTCUSDT")

    def test_symbol_empty_raises(self):
        with self.assertRaises(ValueError):
            validate_symbol("")

    def test_symbol_special_chars_raises(self):
        with self.assertRaises(ValueError):
            validate_symbol("BTC/USDT")

    # --- side ---
    def test_side_buy(self):
        self.assertEqual(validate_side("buy"), "BUY")

    def test_side_sell(self):
        self.assertEqual(validate_side("SELL"), "SELL")

    def test_side_invalid_raises(self):
        with self.assertRaises(ValueError):
            validate_side("HODL")

    # --- order type ---
    def test_type_market(self):
        self.assertEqual(validate_order_type("market"), "MARKET")

    def test_type_limit(self):
        self.assertEqual(validate_order_type("LIMIT"), "LIMIT")

    def test_type_stop_market(self):
        self.assertEqual(validate_order_type("stop_market"), "STOP_MARKET")

    def test_type_invalid_raises(self):
        with self.assertRaises(ValueError):
            validate_order_type("TWAP")

    # --- quantity ---
    def test_quantity_valid(self):
        self.assertEqual(validate_quantity("0.001"), "0.001")

    def test_quantity_zero_raises(self):
        with self.assertRaises(ValueError):
            validate_quantity("0")

    def test_quantity_negative_raises(self):
        with self.assertRaises(ValueError):
            validate_quantity("-1")

    def test_quantity_string_raises(self):
        with self.assertRaises(ValueError):
            validate_quantity("abc")

    # --- price ---
    def test_price_required_for_limit(self):
        with self.assertRaises(ValueError):
            validate_price(None, "LIMIT")

    def test_price_none_ok_for_market(self):
        self.assertIsNone(validate_price(None, "MARKET"))

    def test_price_valid(self):
        self.assertEqual(validate_price("90000", "LIMIT"), "90000")

    def test_price_negative_raises(self):
        with self.assertRaises(ValueError):
            validate_price("-100", "LIMIT")

    # --- stop price ---
    def test_stop_price_required_for_stop_market(self):
        with self.assertRaises(ValueError):
            validate_stop_price(None, "STOP_MARKET")

    def test_stop_price_none_ok_for_limit(self):
        self.assertIsNone(validate_stop_price(None, "LIMIT"))

    def test_stop_price_valid(self):
        self.assertEqual(validate_stop_price("80000", "STOP_MARKET"), "80000")


class TestOrderManagerBuildRequest(unittest.TestCase):
    """Test OrderManager.build_request without any network calls."""

    def setUp(self):
        # Dummy client — build_request never calls the network
        self.client = BinanceClient.__new__(BinanceClient)
        self.manager = OrderManager(self.client)

    def test_market_order_request(self):
        req = self.manager.build_request("btcusdt", "buy", "market", "0.001")
        self.assertEqual(req.symbol, "BTCUSDT")
        self.assertEqual(req.side, "BUY")
        self.assertEqual(req.order_type, "MARKET")
        self.assertEqual(req.quantity, "0.001")
        self.assertIsNone(req.price)

    def test_limit_order_request(self):
        req = self.manager.build_request("ETHUSDT", "SELL", "LIMIT", "0.01", price="3000")
        self.assertEqual(req.price, "3000")
        self.assertIsNone(req.stop_price)

    def test_stop_market_request(self):
        req = self.manager.build_request(
            "BTCUSDT", "BUY", "STOP_MARKET", "0.001", stop_price="80000"
        )
        self.assertEqual(req.stop_price, "80000")
        self.assertIsNone(req.price)

    def test_limit_without_price_raises(self):
        with self.assertRaises(ValueError):
            self.manager.build_request("BTCUSDT", "BUY", "LIMIT", "0.001")

    def test_stop_market_without_stop_price_raises(self):
        with self.assertRaises(ValueError):
            self.manager.build_request("BTCUSDT", "BUY", "STOP_MARKET", "0.001")


class TestClientInit(unittest.TestCase):

    def test_empty_key_raises(self):
        with self.assertRaises(ValueError):
            BinanceClient(api_key="", api_secret="secret")

    def test_empty_secret_raises(self):
        with self.assertRaises(ValueError):
            BinanceClient(api_key="key", api_secret="")

    def test_valid_init(self):
        client = BinanceClient(api_key="testkey", api_secret="testsecret")
        self.assertEqual(client._api_key, "testkey")


if __name__ == "__main__":
    print("=" * 60)
    print("Trading Bot — Offline Unit Tests")
    print("=" * 60)
    unittest.main(verbosity=2)
