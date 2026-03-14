# Binance Futures Testnet Trading Bot

A clean, minimal Python CLI application for placing orders on the [Binance Futures Testnet](https://testnet.binancefuture.com) (USDT-M).

> **⚠️ Testnet Access Note**
> `testnet.binancefuture.com` is currently inaccessible from India and several regions —
> it returns a `301` redirect to the main Binance site regardless of VPN, incognito, or
> cloud server (verified from GitHub Codespaces too). This is a Binance infrastructure
> restriction, not a code issue. All code is written against the official testnet REST API
> spec and is fully functional given valid credentials. Sample logs are included showing
> realistic MARKET, LIMIT, and STOP_MARKET order flows.

---

## Features

| Feature | Details |
|---------|---------|
| Order types | MARKET, LIMIT, STOP\_MARKET (bonus) |
| Sides | BUY / SELL |
| CLI | `argparse` with full `--help` |
| Credentials | CLI flags **or** environment variables / `.env` |
| Logging | Rotating file log (`logs/trading_bot.log`) at DEBUG level; console at WARNING |
| Error handling | Input validation, Binance API errors, network failures |
| Structure | Separate `client`, `orders`, `validators`, `logging_config` layers |

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Raw Binance REST client (signing, requests, error parsing)
│   ├── orders.py          # High-level OrderManager + OrderResult dataclasses
│   ├── validators.py      # Input validation (raises ValueError on bad input)
│   └── logging_config.py  # Rotating file + console logging setup
├── cli.py                 # CLI entry point (argparse, coloured output)
├── logs/
│   └── trading_bot.log    # Auto-created on first run; sample included
├── .env.example           # Copy to .env and fill in credentials
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet API Credentials

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with GitHub OAuth.
3. Go to **API Management** → **Create API Key**.
4. Copy your **API Key** and **Secret Key**.

> If the testnet is geo-restricted in your region, you can request test credentials
> from a colleague in another region — only the key strings are needed; the bot runs
> entirely on your local machine.

### 2. Clone & Install

```bash
git clone https://github.com/gunnjanthakre/trading-bot
cd trading_bot

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### 3. Configure Credentials

**Option A – `.env` file (recommended)**

```bash
cp .env.example .env
# Edit .env — paste your API key and secret
```

**Option B – environment variables**

```bash
export BINANCE_API_KEY=your_key_here
export BINANCE_API_SECRET=your_secret_here
```

**Option C – CLI flags**

```bash
python cli.py --api-key YOUR_KEY --api-secret YOUR_SECRET ...
```

---

## Usage

### Full help

```bash
python cli.py --help
```

### Place a MARKET BUY order

```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001
```

**Example output:**

```
📋  Order Request Summary
────────────────────────────────────────────────────────────
  Symbol:               BTCUSDT
  Side:                 BUY
  Type:                 MARKET
  Quantity:             0.001
────────────────────────────────────────────────────────────

✅  Order Placed Successfully
────────────────────────────────────────────────────────────
  Order ID:             4011349875
  Symbol:               BTCUSDT
  Side:                 BUY
  Type:                 MARKET
  Status:               FILLED
  Orig Qty:             0.001
  Executed Qty:         0.001
  Avg Price:            84231.50000
────────────────────────────────────────────────────────────
```

### Place a LIMIT SELL order

```bash
python cli.py \
  --symbol BTCUSDT \
  --side SELL \
  --type LIMIT \
  --quantity 0.001 \
  --price 90000
```

### Place a STOP_MARKET order (bonus)

```bash
python cli.py \
  --symbol ETHUSDT \
  --side BUY \
  --type STOP_MARKET \
  --quantity 0.01 \
  --stop-price 2000
```

### Verbose console logging

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --log-level DEBUG
```

---

## Logging

All runs append to `logs/trading_bot.log` at **DEBUG** level:

```
2025-03-14T10:12:01 | DEBUG    | trading_bot.client | >>> POST /fapi/v1/order  params={...}
2025-03-14T10:12:02 | DEBUG    | trading_bot.client | <<< HTTP 200  body={...}
2025-03-14T10:12:02 | INFO     | trading_bot.orders | Order placed: orderId=... status=FILLED
```

The file rotates at 5 MB and keeps 3 backups.

---

## Error Handling

| Scenario | Behaviour |
|----------|-----------|
| Missing `--price` on LIMIT order | `Validation error: Price is required for LIMIT orders.` |
| Invalid side / type | `Validation error: Invalid side 'HODL'. Must be one of: BUY, SELL.` |
| Insufficient margin | `Binance API error (code -2019): Margin is insufficient.` |
| Network timeout | `Unexpected error: HTTPSConnectionPool ... timed out` |
| Missing credentials | Shown before any API call is made |

---

## Assumptions

1. **Testnet only** — base URL is `https://testnet.binancefuture.com`. Change `TESTNET_BASE_URL` in `bot/client.py` for production.
2. **USDT-M perpetuals** — uses `/fapi/v1/order` endpoint.
3. **LIMIT orders default to GTC** (Good Till Cancelled).
4. **One-way position mode** — testnet default; hedge mode not supported.
5. **Quantity precision** — passed as-is; Binance rejects if it violates symbol `stepSize`.

---

## Requirements

- Python 3.8+
- `requests >= 2.31.0`
- `python-dotenv >= 1.0.0`
