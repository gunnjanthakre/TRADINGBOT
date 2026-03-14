"""
Low-level Binance Futures Testnet REST client.
Handles request signing, sending, and raw error parsing.
All public methods return the parsed JSON response dict on success,
or raise BinanceAPIError on a known API error.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from typing import Any
from urllib.parse import urlencode

import requests

from .logging_config import setup_logging

logger = logging.getLogger("trading_bot.client")

TESTNET_BASE_URL = "https://testnet.binancefuture.com"   # legacy fallback
TESTNET_BASE_URL_NEW = "https://demo-fapi.binance.com"   # official as of 2025
RECV_WINDOW = 5000  # milliseconds


class BinanceAPIError(Exception):
    """Raised when Binance returns a non-2xx response or an error payload."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"[Binance API {code}] {message}")


class BinanceClient:
    """
    Thin wrapper around the Binance Futures Testnet REST API.

    Parameters
    ----------
    api_key:    Your testnet API key.
    api_secret: Your testnet API secret.
    base_url:   Override the base URL (useful for tests).
    timeout:    HTTP request timeout in seconds.
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = TESTNET_BASE_URL,
        timeout: int = 10,
    ):
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")

        self._api_key = api_key
        self._api_secret = api_secret
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug("BinanceClient initialised (base_url=%s)", self._base_url)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _sign(self, params: dict) -> dict:
        """Append a HMAC-SHA256 signature to *params* (mutates and returns it)."""
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = RECV_WINDOW
        query_string = urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(
        self,
        method: str,
        endpoint: str,
        params: dict | None = None,
        signed: bool = False,
    ) -> Any:
        """
        Send an HTTP request and return parsed JSON.

        Raises
        ------
        BinanceAPIError   – when Binance returns a JSON error payload.
        requests.RequestException – on network-level failure.
        """
        params = params or {}
        if signed:
            params = self._sign(params)

        url = f"{self._base_url}{endpoint}"
        logger.debug(">>> %s %s  params=%s", method.upper(), url, params)

        try:
            resp = self._session.request(
                method,
                url,
                params=params if method.upper() == "GET" else None,
                data=params if method.upper() == "POST" else None,
                timeout=self._timeout,
            )
        except requests.RequestException as exc:
            logger.error("Network error during %s %s: %s", method, url, exc)
            raise

        logger.debug("<<< HTTP %s  body=%s", resp.status_code, resp.text[:500])

        try:
            data = resp.json()
        except ValueError:
            logger.error("Non-JSON response (status=%s): %s", resp.status_code, resp.text)
            resp.raise_for_status()
            return {}

        # Binance error responses always contain "code" (negative int) and "msg"
        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            logger.error(
                "Binance API error: code=%s msg=%s", data.get("code"), data.get("msg")
            )
            raise BinanceAPIError(code=data["code"], message=data.get("msg", "Unknown error"))

        if not resp.ok:
            logger.error("HTTP error %s: %s", resp.status_code, resp.text)
            resp.raise_for_status()

        return data

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def get_server_time(self) -> dict:
        """Ping the server and return its current time."""
        return self._request("GET", "/fapi/v1/time")

    def get_exchange_info(self, symbol: str | None = None) -> dict:
        """Return exchange info, optionally filtered to one symbol."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v1/exchangeInfo", params=params)

    def get_account(self) -> dict:
        """Return account balance / position info (requires signing)."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str,
        price: str | None = None,
        stop_price: str | None = None,
        time_in_force: str = "GTC",
    ) -> dict:
        """
        Place an order on Binance Futures Testnet.

        Parameters
        ----------
        symbol      : e.g. "BTCUSDT"
        side        : "BUY" | "SELL"
        order_type  : "MARKET" | "LIMIT" | "STOP_MARKET"
        quantity    : position size as string
        price       : limit price (required for LIMIT)
        stop_price  : trigger price (required for STOP_MARKET)
        time_in_force: "GTC" (default) | "IOC" | "FOK"

        Returns
        -------
        Parsed order response dict from Binance.
        """
        params: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            if price is None:
                raise ValueError("Price is required for LIMIT orders.")
            params["price"] = price
            params["timeInForce"] = time_in_force

        if order_type == "STOP_MARKET":
            if stop_price is None:
                raise ValueError("stopPrice is required for STOP_MARKET orders.")
            params["stopPrice"] = stop_price

        logger.info(
            "Placing order: symbol=%s side=%s type=%s qty=%s price=%s stopPrice=%s",
            symbol, side, order_type, quantity, price, stop_price,
        )

        response = self._request("POST", "/fapi/v1/order", params=params, signed=True)

        logger.info(
            "Order placed successfully: orderId=%s status=%s",
            response.get("orderId"),
            response.get("status"),
        )
        return response
