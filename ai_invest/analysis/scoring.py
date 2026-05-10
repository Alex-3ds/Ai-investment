from __future__ import annotations

import math

from ai_invest.analysis.indicators import compute_all
from ai_invest.data.types import Asset, ScoredAsset


def score_assets(assets: list[Asset]) -> list[ScoredAsset]:
    scored: list[ScoredAsset] = []
    for a in assets:
        try:
            ind = compute_all(a.history["close"])
        except Exception:
            continue
        if any(_is_nan(v) for v in (ind["sma50"], ind["return_30d_pct"])):
            continue
        s = _composite_score(ind)
        scored.append(ScoredAsset(asset=a, score=s, indicators=ind))
    scored.sort(key=lambda x: x.score, reverse=True)
    return scored


def _composite_score(ind: dict[str, float]) -> float:
    trend = _trend_score(ind) * 0.35
    momentum = _momentum_score(ind) * 0.25
    rsi_score = _rsi_score(ind["rsi14"]) * 0.15
    macd_score = _macd_score(ind) * 0.15
    drawdown = _drawdown_score(ind["pct_from_52w_high"]) * 0.10
    total = (trend + momentum + rsi_score + macd_score + drawdown) * 100
    return max(0.0, min(100.0, total))


def _trend_score(ind: dict[str, float]) -> float:
    above_50 = ind["price_vs_sma50_pct"] > 0
    above_200 = (
        ind["price_vs_sma200_pct"] > 0
        if not _is_nan(ind["price_vs_sma200_pct"])
        else above_50
    )
    score = 0.0
    if above_50:
        score += 0.5
    if above_200:
        score += 0.5
    # tame extension: +20% above SMA50 starts to penalize
    excess = max(0.0, ind["price_vs_sma50_pct"] - 20)
    score -= min(0.3, excess / 100)
    return max(0.0, min(1.0, score))


def _momentum_score(ind: dict[str, float]) -> float:
    r30 = ind["return_30d_pct"]
    if _is_nan(r30):
        return 0.5
    # logistic squashing: +20% -> ~0.88, 0% -> 0.5, -20% -> ~0.12
    return float(1.0 / (1.0 + math.exp(-r30 / 8.0)))


def _rsi_score(rsi: float) -> float:
    if _is_nan(rsi):
        return 0.5
    # Reward 40-60 (healthy), penalize >70 (overbought) and <25 (capitulating)
    if rsi < 25:
        return 0.2
    if rsi < 40:
        return 0.7  # recovering
    if rsi <= 60:
        return 1.0
    if rsi <= 70:
        return 0.6
    return 0.2


def _macd_score(ind: dict[str, float]) -> float:
    hist = ind["macd_hist"]
    if _is_nan(hist):
        return 0.5
    return 1.0 if hist > 0 else 0.3


def _drawdown_score(pct_from_high: float) -> float:
    """Modest drawdown is a setup; near highs or deep drawdown both score lower."""
    if _is_nan(pct_from_high):
        return 0.5
    d = abs(pct_from_high)
    if d < 3:
        return 0.4  # extended
    if d < 15:
        return 0.9  # healthy pullback
    if d < 30:
        return 0.6
    return 0.3  # deep drawdown — risky


def _is_nan(x: float) -> bool:
    return x != x  # NaN check
