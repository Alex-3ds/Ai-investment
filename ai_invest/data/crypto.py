from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

import pandas as pd
import requests

from ai_invest.data.types import Asset

COINGECKO_BASE = "https://api.coingecko.com/api/v3"


def fetch_crypto_universe(top_n: int = 100, history_days: int = 365) -> list[Asset]:
    """Fetch top-N crypto by market cap with daily price history.

    Uses CoinGecko's free public API. Free tier is rate limited (~30 req/min)
    so we sleep between history calls.
    """
    markets = _fetch_markets(top_n)
    assets: list[Asset] = []
    for entry in markets:
        coin_id = entry["id"]
        symbol = entry["symbol"].upper()
        name = entry["name"]
        price = float(entry["current_price"])
        market_cap = float(entry.get("market_cap") or 0.0)
        history = _fetch_history(coin_id, days=history_days)
        if history is None or len(history) < 60:
            continue
        assets.append(
            Asset(
                symbol=symbol,
                name=name,
                asset_class="crypto",
                price=price,
                market_cap=market_cap,
                history=history,
            )
        )
        time.sleep(2.2)  # stay under CoinGecko free-tier rate limit
    return assets


def _fetch_markets(top_n: int) -> list[dict]:
    url = f"{COINGECKO_BASE}/coins/markets"
    params = {
        "vs_currency": "usd",
        "order": "market_cap_desc",
        "per_page": min(top_n, 250),
        "page": 1,
        "sparkline": "false",
    }
    resp = requests.get(url, params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()


def _fetch_history(coin_id: str, days: int) -> pd.DataFrame | None:
    url = f"{COINGECKO_BASE}/coins/{coin_id}/market_chart"
    params = {"vs_currency": "usd", "days": days, "interval": "daily"}
    try:
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
    except (requests.RequestException, ValueError):
        return None
    prices = data.get("prices", [])
    if not prices:
        return None
    df = pd.DataFrame(prices, columns=["ts", "close"])
    df["date"] = pd.to_datetime(df["ts"], unit="ms", utc=True).dt.normalize()
    df = df.drop_duplicates("date", keep="last").set_index("date")[["close"]]
    cutoff = datetime.now(timezone.utc) - timedelta(days=days + 5)
    df = df[df.index >= pd.Timestamp(cutoff)]
    return df
