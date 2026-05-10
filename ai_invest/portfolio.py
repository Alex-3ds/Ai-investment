from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ai_invest.data.types import ScoredAsset


@dataclass
class Position:
    symbol: str
    name: str
    asset_class: str
    weight_pct: float
    dollar_amount: float
    price: float
    rationale: str


def propose_allocation(
    candidates: list[ScoredAsset],
    ai_notes: dict[str, dict[str, Any]],
    budget: float = 100.0,
) -> list[Position]:
    """Choose up to 5 positions and size them.

    Selection logic:
      1. If Claude returned recommendations, prefer 'buy' candidates.
      2. Otherwise fall back to the top 4 by quant score.
      3. Size by quant-score weight, with a min 10% / max 40% cap per position.
    """
    picks: list[ScoredAsset] = []
    if ai_notes:
        for c in candidates:
            note = ai_notes.get(c.symbol) or ai_notes.get(c.symbol.upper())
            if note and note.get("recommendation") == "buy":
                picks.append(c)
            if len(picks) >= 5:
                break

    if not picks:
        picks = candidates[:4]
    if not picks:
        return []

    raw_weights = [max(0.01, c.score) for c in picks]
    total = sum(raw_weights)
    weights = [w / total for w in raw_weights]
    weights = _apply_caps(weights, min_w=0.10, max_w=0.40)

    positions: list[Position] = []
    for c, w in zip(picks, weights):
        rationale = _rationale_for(c, ai_notes)
        positions.append(
            Position(
                symbol=c.symbol,
                name=c.name,
                asset_class=c.asset_class,
                weight_pct=round(w * 100, 1),
                dollar_amount=round(w * budget, 2),
                price=round(c.indicators["price"], 4),
                rationale=rationale,
            )
        )
    return positions


def _apply_caps(weights: list[float], min_w: float, max_w: float) -> list[float]:
    n = len(weights)
    if n == 0:
        return weights
    # clamp
    capped = [max(min_w, min(max_w, w)) for w in weights]
    # renormalize
    total = sum(capped)
    if total == 0:
        return [1 / n] * n
    return [w / total for w in capped]


def _rationale_for(c: ScoredAsset, ai_notes: dict[str, dict[str, Any]]) -> str:
    note = ai_notes.get(c.symbol) or ai_notes.get(c.symbol.upper())
    if note and note.get("bull_case"):
        return str(note["bull_case"])
    ind = c.indicators
    parts = [f"Quant score {c.score:.0f}/100."]
    if ind.get("price_vs_sma200_pct", 0) > 0:
        parts.append("Price above 200-day SMA (uptrend).")
    if 40 <= ind.get("rsi14", 50) <= 60:
        parts.append("RSI in healthy 40-60 zone.")
    if ind.get("return_30d_pct", 0) > 5:
        parts.append(f"+{ind['return_30d_pct']:.1f}% over 30d.")
    return " ".join(parts)
