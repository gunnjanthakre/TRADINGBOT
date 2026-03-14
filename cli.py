#!/usr/bin/env python3
"""
cli.py – Command-line interface for the Binance Futures Testnet trading bot.

Usage examples:
  # Market BUY
  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  # Limit SELL
  python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 95000

  # Stop-Market BUY (bonus order type)
  python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 85000
"""

from __future__ import annotations

import argparse
import os
import sys
from textwrap import dedent

# ── make sure package imports work when running cli.py directly ─────────────
sys.path.insert(0, os.path.dirname(__file__))

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv is optional; credentials can come from env or flags

from bot.logging_config import setup_logging
from bot.client import BinanceClient, BinanceAPIError
from bot.orders import OrderManager
from bot.validators import VALID_SIDES, VALID_ORDER_TYPES


# ── ANSI colour helpers (degraded gracefully on Windows) ───────────────────
def _c(code: str, text: str) -> str:
    if sys.stdout.isatty():
        return f"\033[{code}m{text}\033[0m"
    return text


GREEN   = lambda t: _c("32;1", t)
RED     = lambda t: _c("31;1", t)
CYAN    = lambda t: _c("36;1", t)
YELLOW  = lambda t: _c("33;1", t)
BOLD    = lambda t: _c("1", t)
DIM     = lambda t: _c("2", t)


# ── argument parser ────────────────────────────────────────────────────────
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=dedent("""\
            Binance Futures Testnet – simple order placer
            ─────────────────────────────────────────────
            Place MARKET, LIMIT, or STOP_MARKET orders on the
            USDT-M Binance Futures Testnet via the REST API.

            API credentials can be supplied via flags or environment variables:
              BINANCE_API_KEY    – your testnet API key
              BINANCE_API_SECRET – your testnet API secret
        """),
    )

    # ── credentials (flags override env vars) ──────────────────────────────
    creds = parser.add_argument_group("credentials")
    creds.add_argument(
        "--api-key",
        default=os.getenv("BINANCE_API_KEY"),
        metavar="KEY",
        help="Testnet API key (or set BINANCE_API_KEY env var)",
    )
    creds.add_argument(
        "--api-secret",
        default=os.getenv("BINANCE_API_SECRET"),
        metavar="SECRET",
        help="Testnet API secret (or set BINANCE_API_SECRET env var)",
    )

    # ── order parameters ───────────────────────────────────────────────────
    order = parser.add_argument_group("order parameters")
    order.add_argument(
        "--symbol", "-s",
        required=True,
        metavar="SYMBOL",
        help="Trading pair, e.g. BTCUSDT",
    )
    order.add_argument(
        "--side",
        required=True,
        choices=sorted(VALID_SIDES),
        metavar="SIDE",
        help=f"Order direction: {', '.join(sorted(VALID_SIDES))}",
    )
    order.add_argument(
        "--type", "-t",
        dest="order_type",
        required=True,
        choices=sorted(VALID_ORDER_TYPES),
        metavar="TYPE",
        help=f"Order type: {', '.join(sorted(VALID_ORDER_TYPES))}",
    )
    order.add_argument(
        "--quantity", "-q",
        required=True,
        metavar="QTY",
        help="Order quantity (contract size)",
    )
    order.add_argument(
        "--price", "-p",
        default=None,
        metavar="PRICE",
        help="Limit price (required for LIMIT orders)",
    )
    order.add_argument(
        "--stop-price",
        default=None,
        metavar="STOP_PRICE",
        help="Stop trigger price (required for STOP_MARKET orders)",
    )

    # ── misc ───────────────────────────────────────────────────────────────
    parser.add_argument(
        "--log-level",
        default="WARNING",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Console log level (default: WARNING). File always gets DEBUG.",
    )

    return parser


# ── output helpers ────────────────────────────────────────────────────────
def print_separator(char: str = "─", width: int = 60) -> None:
    print(DIM(char * width))


def print_request_summary(args: argparse.Namespace) -> None:
    print()
    print(BOLD("📋  Order Request Summary"))
    print_separator()
    rows = [
        ("Symbol",     args.symbol.upper()),
        ("Side",       CYAN(args.side.upper())),
        ("Type",       args.order_type.upper()),
        ("Quantity",   args.quantity),
    ]
    if args.price:
        rows.append(("Price", args.price))
    if args.stop_price:
        rows.append(("Stop Price", args.stop_price))
    for label, value in rows:
        print(f"  {BOLD(label + ':'): <22} {value}")
    print_separator()


def print_order_result(result) -> None:
    print()
    print(GREEN("✅  Order Placed Successfully"))
    print_separator()
    rows = [
        ("Order ID",      str(result.order_id)),
        ("Symbol",        result.symbol),
        ("Side",          CYAN(result.side)),
        ("Type",          result.order_type),
        ("Status",        YELLOW(result.status)),
        ("Orig Qty",      result.orig_qty),
        ("Executed Qty",  result.executed_qty),
        ("Avg Price",     result.avg_price if result.avg_price != "0" else DIM("N/A (pending)")),
    ]
    for label, value in rows:
        print(f"  {BOLD(label + ':'): <22} {value}")
    print_separator()
    print()


def print_error(title: str, detail: str) -> None:
    print()
    print(RED(f"❌  {title}"))
    print_separator()
    print(f"  {detail}")
    print_separator()
    print()


# ── main ──────────────────────────────────────────────────────────────────
def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    # Set up logging before anything else
    setup_logging(log_level=args.log_level)

    # ── validate credentials ──────────────────────────────────────────────
    if not args.api_key or not args.api_secret:
        print_error(
            "Missing API credentials",
            "Provide --api-key / --api-secret or set BINANCE_API_KEY / BINANCE_API_SECRET.",
        )
        return 1

    # ── print what we are about to do ─────────────────────────────────────
    print_request_summary(args)

    # ── build client + manager ─────────────────────────────────────────────
    try:
        client = BinanceClient(api_key=args.api_key, api_secret=args.api_secret)
        manager = OrderManager(client)
    except ValueError as exc:
        print_error("Configuration error", str(exc))
        return 1

    # ── place the order ───────────────────────────────────────────────────
    try:
        result = manager.place(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValueError as exc:
        print_error("Validation error", str(exc))
        return 1
    except BinanceAPIError as exc:
        print_error(
            f"Binance API error (code {exc.code})",
            exc.message,
        )
        return 1
    except Exception as exc:
        print_error("Unexpected error", str(exc))
        return 1

    # ── display result ─────────────────────────────────────────────────────
    print_order_result(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
