from __future__ import annotations

import json
import os
from typing import Any

import anthropic

from ai_invest.data.types import ScoredAsset

SYSTEM_PROMPT = """You are a cautious quantitative analyst helping a retail investor with a $100 test portfolio.

For each candidate asset, you will receive:
- ticker, name, asset class (crypto or stock)
- a quant composite score (0-100) and the underlying technical indicators

Your job, for each candidate, is to produce structured JSON with:
- bull_case: 2-3 sentences
- bear_case: 2-3 sentences
- confidence: "low" | "medium" | "high"
- recommendation: "buy" | "watch" | "skip"
- key_risk: one sentence naming the single biggest risk

Rules:
- Be honest about uncertainty. Most setups have a real bear case.
- Do not promise returns. Markets are not predictable.
- For low-quality setups (overbought, broken trend, deep drawdown without reversal), say "skip".
- Prefer "watch" over "buy" when the technicals are mixed.
- For a $100 portfolio, recommend at most 5 "buy" assets total across the candidate set.
- Do not recommend leveraged tokens, meme coins with sub-$50M market cap, or stocks under $1.

Return a JSON object whose keys are the candidate symbols and values are the structured analysis above. Return only JSON, no prose.
"""


def analyze_candidates(
    candidates: list[ScoredAsset],
    model: str = "claude-opus-4-7",
) -> dict[str, dict[str, Any]]:
    if not candidates:
        return {}
    if not os.getenv("ANTHROPIC_API_KEY"):
        return {}

    client = anthropic.Anthropic()
    payload = _build_user_payload(candidates)

    response = client.messages.create(
        model=model,
        max_tokens=8000,
        thinking={"type": "adaptive"},
        output_config={"effort": "high"},
        system=[
            {
                "type": "text",
                "text": SYSTEM_PROMPT,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[{"role": "user", "content": payload}],
    )

    text = next((b.text for b in response.content if b.type == "text"), "")
    return _parse_json(text)


def _build_user_payload(candidates: list[ScoredAsset]) -> str:
    rows = []
    for c in candidates:
        ind = c.indicators
        rows.append(
            {
                "symbol": c.symbol,
                "name": c.name,
                "asset_class": c.asset_class,
                "quant_score": round(c.score, 1),
                "price": round(ind["price"], 4),
                "rsi14": round(ind["rsi14"], 1),
                "price_vs_sma50_pct": _r(ind["price_vs_sma50_pct"]),
                "price_vs_sma200_pct": _r(ind["price_vs_sma200_pct"]),
                "macd_hist": _r(ind["macd_hist"]),
                "return_30d_pct": _r(ind["return_30d_pct"]),
                "return_90d_pct": _r(ind["return_90d_pct"]),
                "volatility_30d_pct": _r(ind["volatility_30d_pct"]),
                "pct_from_52w_high": _r(ind["pct_from_52w_high"]),
            }
        )
    return (
        "Here are the top quant-screened candidates. Analyze each and return the JSON object.\n\n"
        + json.dumps(rows, indent=2)
    )


def _r(x: float) -> float | None:
    if x != x:  # NaN
        return None
    return round(float(x), 2)


def _parse_json(text: str) -> dict[str, dict[str, Any]]:
    text = text.strip()
    if text.startswith("```"):
        # strip code fences
        lines = [ln for ln in text.splitlines() if not ln.startswith("```")]
        text = "\n".join(lines)
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        # try to locate the first { ... } block
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1:
            return {}
        try:
            data = json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            return {}
    if not isinstance(data, dict):
        return {}
    return data
