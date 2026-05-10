# ai-investment

Hybrid AI + quant research tool that screens crypto and stocks, scores candidates with technical indicators, has Claude Opus 4.7 weigh in on the top picks, and proposes how to allocate a small ($100 default) test portfolio.

## Important — read this first

- **This is a research tool, not a trading bot.** It does not place orders, hold custody of funds, or guarantee returns. No tool can.
- **Markets are risky.** You can lose your entire $100. Past performance and technical signals are not predictive.
- **Fees matter at $100.** Stock brokerage commissions, crypto exchange fees, and spreads can eat a meaningful percentage of a small balance. The tool flags this but cannot eliminate it.
- **You execute trades yourself**, on a brokerage / exchange of your choice, after reviewing the recommendations.

If you are not comfortable with the above, stop here.

## What it does

1. **Pulls market data** for the top ~100 cryptocurrencies (CoinGecko, free API) and the S&P 500 stock universe (Yahoo Finance via `yfinance`).
2. **Computes technical indicators** for each asset: RSI(14), MACD, SMA50/SMA200 trend, 30-day return, 30-day volatility, distance from 52-week high.
3. **Scores every asset** on a composite "opportunity" score (momentum + trend + mean-reversion signals, normalized).
4. **Sends the top N candidates** (default 8 crypto + 8 stocks) to Claude Opus 4.7, which writes a brief bull/bear case for each and ranks them.
5. **Proposes a $100 allocation** across the top 3-5 picks, with position sizing notes that account for fees and minimum trade sizes.

## Install

Requires Python 3.10+.

```bash
git clone https://github.com/alex-3ds/ai-investment
cd ai-investment
pip install -e .
```

Set your Anthropic API key:

```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

## Usage

Full research run (crypto + stocks, ~1-2 minutes):

```bash
ai-invest research
```

Only crypto, custom budget:

```bash
ai-invest research --asset-class crypto --budget 100
```

Quant-only (skip Claude, faster and free):

```bash
ai-invest research --no-ai
```

Options:

```
--asset-class {crypto,stocks,both}   default: both
--budget FLOAT                        portfolio size in USD (default: 100)
--top-n INT                           candidates to send to Claude (default: 8 per class)
--ai / --no-ai                        toggle Claude analysis (default: --ai)
--model TEXT                          Claude model id (default: claude-opus-4-7)
```

## How the score works

Each asset gets a 0-100 composite score combining:

- **Trend** (35%) — price above SMA50 and SMA200, golden-cross status
- **Momentum** (25%) — 30-day return, normalized
- **Mean-reversion** (15%) — RSI in the 30-50 "recovering" band scores higher than 70+ overbought
- **MACD** (15%) — bullish crossover = positive
- **Drawdown opportunity** (10%) — moderate distance from 52-week high (not too extended, not in freefall)

This is a generic screen, not a strategy with an edge. Treat it as a starting point for further research.

## What Claude actually does

For the top candidates from the quant screen, Claude gets the indicator values and writes:

- A 2-3 sentence bull case
- A 2-3 sentence bear case
- A confidence score (low / medium / high)
- A recommendation (buy / watch / skip)

Claude is **not** given news, fundamentals, or social sentiment in this version — only the technical data. That's a real limitation. Future versions could add news ingestion or fundamentals lookup.

## Limitations and known issues

- **Universe is curated, not exhaustive.** "All crypto" really means top ~100 by market cap; "all stocks" means S&P 500. Small caps and altcoins outside these lists are not screened.
- **No fundamentals.** Stock screening is purely technical. A company's earnings, debt, sector dynamics — not considered.
- **No fee modeling for specific brokers/exchanges.** Allocation suggestions assume you can buy fractional shares and crypto.
- **No backtesting.** Scores are computed on current data only.
- **Claude can be wrong.** It is good at pattern recognition over the data you give it; it is not omniscient.

## Disclaimer

This software is provided for educational and research purposes. It is not investment advice. The authors and Anthropic are not responsible for any losses incurred from using this tool. Consult a licensed financial advisor before making investment decisions.
