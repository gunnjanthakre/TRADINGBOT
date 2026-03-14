"""
High-level order management layer.
Sits between the CLI and the raw BinanceClient.
Handles validation, delegates to the client, and formats results.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from .client import BinanceClient, BinanceAPIError
from .validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)

logger = logging.getLogger("trading_bot.orders")


@dataclass
class OrderRequest:
    """Validated, normalised order parameters."""

    symbol: str
    side: str
    order_type: str
    quantity: str
    price: str | None = None
    stop_price: str | None = None


@dataclass
class OrderResult:
    """Parsed response from a successful order placement."""

    order_id: int
    symbol: str
    side: str
    order_type: str
    status: str
    orig_qty: str
    executed_qty: str
    avg_price: str
    raw: dict = field(repr=False)

    @classmethod
    def from_response(cls, resp: dict) -> "OrderResult":
        return cls(
            order_id=resp.get("orderId", 0),
            symbol=resp.get("symbol", ""),
            side=resp.get("side", ""),
            order_type=resp.get("type", ""),
            status=resp.get("status", ""),
            orig_qty=resp.get("origQty", "0"),
            executed_qty=resp.get("executedQty", "0"),
            avg_price=resp.get("avgPrice", "0"),
            raw=resp,
        )


class OrderManager:
    """
    Orchestrates order validation and placement.

    Usage
    -----
    manager = OrderManager(client)
    result  = manager.place(symbol, side, order_type, quantity, price, stop_price)
    """

    def __init__(self, client: BinanceClient):
        self._client = client

    def build_request(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str | float,
        price: str | float | None = None,
        stop_price: str | float | None = None,
    ) -> OrderRequest:
        """Validate all inputs and return a structured OrderRequest."""
        sym = validate_symbol(symbol)
        s = validate_side(side)
        ot = validate_order_type(order_type)
        qty = validate_quantity(quantity)
        p = validate_price(price, ot)
        sp = validate_stop_price(stop_price, ot)

        logger.debug(
            "OrderRequest built: %s %s %s qty=%s price=%s stopPrice=%s",
            s, ot, sym, qty, p, sp,
        )
        return OrderRequest(
            symbol=sym, side=s, order_type=ot, quantity=qty, price=p, stop_price=sp
        )

    def place(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str | float,
        price: str | float | None = None,
        stop_price: str | float | None = None,
    ) -> OrderResult:
        """
        Validate inputs, place the order, and return an OrderResult.

        Raises
        ------
        ValueError        – on bad input parameters.
        BinanceAPIError   – when Binance rejects the order.
        requests.RequestException – on network failure.
        """
        req = self.build_request(symbol, side, order_type, quantity, price, stop_price)

        response = self._client.place_order(
            symbol=req.symbol,
            side=req.side,
            order_type=req.order_type,
            quantity=req.quantity,
            price=req.price,
            stop_price=req.stop_price,
        )

        result = OrderResult.from_response(response)
        logger.info(
            "OrderResult: orderId=%s status=%s executedQty=%s avgPrice=%s",
            result.order_id,
            result.status,
            result.executed_qty,
            result.avg_price,
        )
        return result
