from __future__ import annotations

import numpy as np
import pandas as pd


def rsi(close: pd.Series, period: int = 14) -> float:
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    if loss.iloc[-1] == 0 or pd.isna(loss.iloc[-1]):
        return 100.0
    rs = gain.iloc[-1] / loss.iloc[-1]
    return float(100 - (100 / (1 + rs)))


def sma(close: pd.Series, period: int) -> float:
    if len(close) < period:
        return float("nan")
    return float(close.rolling(period).mean().iloc[-1])


def macd_signal(close: pd.Series) -> tuple[float, float]:
    """Return (macd, signal) latest values."""
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    signal = macd.ewm(span=9, adjust=False).mean()
    return float(macd.iloc[-1]), float(signal.iloc[-1])


def return_pct(close: pd.Series, days: int) -> float:
    if len(close) <= days:
        return float("nan")
    past = close.iloc[-days - 1]
    if past == 0 or pd.isna(past):
        return float("nan")
    return float((close.iloc[-1] / past - 1) * 100)


def volatility_pct(close: pd.Series, days: int = 30) -> float:
    if len(close) <= days:
        return float("nan")
    daily_returns = close.pct_change().tail(days)
    return float(daily_returns.std(ddof=0) * np.sqrt(252) * 100)


def pct_from_high(close: pd.Series, days: int = 252) -> float:
    window = close.tail(days)
    if window.empty:
        return float("nan")
    high = window.max()
    if high == 0 or pd.isna(high):
        return float("nan")
    return float((close.iloc[-1] / high - 1) * 100)


def compute_all(close: pd.Series) -> dict[str, float]:
    sma50 = sma(close, 50)
    sma200 = sma(close, 200)
    macd, sig = macd_signal(close)
    last = float(close.iloc[-1])
    return {
        "price": last,
        "rsi14": rsi(close, 14),
        "sma50": sma50,
        "sma200": sma200,
        "price_vs_sma50_pct": (last / sma50 - 1) * 100 if sma50 == sma50 else float("nan"),
        "price_vs_sma200_pct": (last / sma200 - 1) * 100 if sma200 == sma200 else float("nan"),
        "macd": macd,
        "macd_signal": sig,
        "macd_hist": macd - sig,
        "return_30d_pct": return_pct(close, 30),
        "return_90d_pct": return_pct(close, 90),
        "volatility_30d_pct": volatility_pct(close, 30),
        "pct_from_52w_high": pct_from_high(close, 252),
    }
