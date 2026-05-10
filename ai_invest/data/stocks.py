from __future__ import annotations

import io
from datetime import datetime, timedelta

import pandas as pd
import requests
import yfinance as yf

from ai_invest.data.types import Asset

SP500_URL = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"


def fetch_stock_universe(history_days: int = 365) -> list[Asset]:
    """Fetch S&P 500 constituents with daily price history."""
    tickers = _fetch_sp500_tickers()
    end = datetime.utcnow().date()
    start = end - timedelta(days=history_days + 10)

    assets: list[Asset] = []
    # yfinance bulk download is much faster than per-ticker
    yf_tickers = [t.replace(".", "-") for t in tickers]
    data = yf.download(
        tickers=yf_tickers,
        start=start.isoformat(),
        end=end.isoformat(),
        interval="1d",
        group_by="ticker",
        auto_adjust=True,
        progress=False,
        threads=True,
    )

    for original, yf_symbol in zip(tickers, yf_tickers):
        try:
            sub = data[yf_symbol]
        except KeyError:
            continue
        closes = sub["Close"].dropna() if "Close" in sub else None
        if closes is None or len(closes) < 60:
            continue
        history = pd.DataFrame({"close": closes.astype(float)})
        history.index = pd.to_datetime(history.index)
        price = float(history["close"].iloc[-1])
        assets.append(
            Asset(
                symbol=original,
                name=original,
                asset_class="stock",
                price=price,
                market_cap=None,
                history=history,
            )
        )
    return assets


def _fetch_sp500_tickers() -> list[str]:
    headers = {"User-Agent": "Mozilla/5.0 ai-investment-tool"}
    resp = requests.get(SP500_URL, headers=headers, timeout=30)
    resp.raise_for_status()
    tables = pd.read_html(io.StringIO(resp.text))
    df = tables[0]
    return [str(s).strip() for s in df["Symbol"].tolist()]
