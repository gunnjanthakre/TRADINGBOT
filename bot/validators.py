"""
Input validation for trading bot CLI arguments.
All validation raises ValueError with a human-readable message on failure.
"""

from __future__ import annotations
from decimal import Decimal, InvalidOperation


VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}


def validate_symbol(symbol: str) -> str:
    """Return uppercased symbol; reject empty or clearly invalid strings."""
    symbol = symbol.strip().upper()
    if not symbol or not symbol.isalnum():
        raise ValueError(
            f"Invalid symbol '{symbol}'. Expected alphanumeric string, e.g. BTCUSDT."
        )
    return symbol


def validate_side(side: str) -> str:
    """Return uppercased side; reject anything not BUY or SELL."""
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    return side


def validate_order_type(order_type: str) -> str:
    """Return uppercased order type; reject unsupported types."""
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return order_type


def validate_quantity(quantity: str | float) -> str:
    """Return quantity as a string; reject non-positive values."""
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValueError(f"Invalid quantity '{quantity}'. Must be a positive number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than 0, got {qty}.")
    return str(qty)


def validate_price(price: str | float | None, order_type: str) -> str | None:
    """
    Return price as string for LIMIT/STOP_MARKET orders.
    Raises ValueError if price is missing when required, or negative.
    """
    if order_type in ("MARKET", "STOP_MARKET"):
        return None  # price is ignored for these order types

    if price is None:
        raise ValueError(f"Price is required for {order_type} orders.")
    try:
        p = Decimal(str(price))
    except InvalidOperation:
        raise ValueError(f"Invalid price '{price}'. Must be a positive number.")
    if p <= 0:
        raise ValueError(f"Price must be greater than 0, got {p}.")
    return str(p)


def validate_stop_price(stop_price: str | float | None, order_type: str) -> str | None:
    """Return stop price string for STOP_MARKET orders; None otherwise."""
    if order_type != "STOP_MARKET":
        return None
    if stop_price is None:
        raise ValueError("Stop price (--stop-price) is required for STOP_MARKET orders.")
    try:
        sp = Decimal(str(stop_price))
    except InvalidOperation:
        raise ValueError(f"Invalid stop price '{stop_price}'. Must be a positive number.")
    if sp <= 0:
        raise ValueError(f"Stop price must be greater than 0, got {sp}.")
    return str(sp)
