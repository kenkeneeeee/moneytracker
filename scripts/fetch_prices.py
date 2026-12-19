#!/usr/bin/env python3
"""
Fetch latest USD/MYR FX rate and stock/ETF prices via yfinance
and write them to prices.json in the repository root.

To add or remove tickers, edit US_TICKERS or MY_TICKERS below
(or provide an optional tickers.json in the repo root).
"""

from datetime import datetime, timezone
import json
from pathlib import Path
import sys

try:
    import yfinance as yf
except ImportError:
    print("Error: yfinance is not installed. Run: pip install yfinance", file=sys.stderr)
    sys.exit(1)

REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_PATH = REPO_ROOT / "prices.json"
TICKERS_CONFIG_PATH = REPO_ROOT / "tickers.json"

FX_TICKER = "MYR=X"

# US stocks & ETFs (symbol -> yfinance ticker)
US_TICKERS = {
    "AAPL": "AAPL",
    "AMAT": "AMAT",
    "AVGO": "AVGO",
    "GOOG": "GOOG",
    "IAUM": "IAUM",
    "QQQM": "QQQM",
    "RKLB": "RKLB",
    "SKHY": "SKHY",
    "SOXL": "SOXL",
    "SPMO": "SPMO",
    "TSM": "TSM",
    "VOO": "VOO",
}

# Malaysian stocks on Bursa Malaysia (clean symbol -> .KL ticker)
MY_TICKERS = {
    "KOPI": "0338.KL",
    "VS": "6963.KL",
    "ZETRIX": "0138.KL",
}


def load_ticker_map():
    """Merge default ticker lists with optional tickers.json if present."""
    ticker_map = {}
    ticker_map.update(US_TICKERS)
    ticker_map.update(MY_TICKERS)

    if TICKERS_CONFIG_PATH.exists():
        try:
            custom = json.loads(TICKERS_CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(custom, dict):
                if "us" in custom and isinstance(custom["us"], list):
                    for sym in custom["us"]:
                        clean = str(sym).strip().upper()
                        if clean:
                            ticker_map[clean] = clean
                if "my" in custom and isinstance(custom["my"], dict):
                    for clean, yf_sym in custom["my"].items():
                        ticker_map[str(clean).strip().upper()] = str(yf_sym).strip()
        except Exception as exc:
            print(f"Warning: could not read tickers.json ({exc}); using defaults.")

    return ticker_map


def load_existing_data():
    """Load previous prices.json as fallback for failed tickers."""
    if not OUTPUT_PATH.exists():
        return {"usdToMyr": 4.45, "prices": {}}
    try:
        data = json.loads(OUTPUT_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return {
                "usdToMyr": data.get("usdToMyr", 4.45),
                "prices": data.get("prices", {}) if isinstance(data.get("prices"), dict) else {},
            }
    except Exception as exc:
        print(f"Warning: could not read existing prices.json ({exc}).")
    return {"usdToMyr": 4.45, "prices": {}}


def fetch_latest_price(yf_symbol: str):
    """Fetch the latest closing/market price for a single yfinance symbol."""
    ticker = yf.Ticker(yf_symbol)
    hist = ticker.history(period="5d")
    if hist is None or hist.empty or "Close" not in hist:
        raise ValueError(f"No historical price data returned for {yf_symbol}")
    closes = hist["Close"].dropna()
    if closes.empty:
        raise ValueError(f"Close series is empty for {yf_symbol}")
    return round(float(closes.iloc[-1]), 4)


def main():
    existing = load_existing_data()
    prices = dict(existing.get("prices", {}))
    usd_to_myr = existing.get("usdToMyr", 4.45)

    # Fetch FX rate (USD -> MYR)
    try:
        fx = fetch_latest_price(FX_TICKER)
        usd_to_myr = round(fx, 4)
        print(f"[OK] {FX_TICKER} (usdToMyr): {usd_to_myr}")
    except Exception as exc:
        print(f"[WARN] Failed to fetch {FX_TICKER}: {exc}. Keeping previous {usd_to_myr}")

    # Fetch stock/ETF tickers
    ticker_map = load_ticker_map()
    for clean_symbol, yf_symbol in ticker_map.items():
        try:
            price = fetch_latest_price(yf_symbol)
            prices[clean_symbol] = price
            print(f"[OK] {clean_symbol} ({yf_symbol}): {price}")
        except Exception as exc:
            prev = prices.get(clean_symbol)
            if prev is not None:
                print(f"[WARN] Failed {clean_symbol} ({yf_symbol}): {exc}. Keeping previous {prev}")
            else:
                print(f"[WARN] Failed {clean_symbol} ({yf_symbol}): {exc}. Skipping.")

    payload = {
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "usdToMyr": usd_to_myr,
        "prices": dict(sorted(prices.items())),
    }

    OUTPUT_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {OUTPUT_PATH} with {len(prices)} tickers.")


if __name__ == "__main__":
    main()
