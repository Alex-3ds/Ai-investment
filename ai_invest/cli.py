from __future__ import annotations

import os
import sys
from typing import Literal

import click
from rich.console import Console

from ai_invest.ai.claude_analyst import analyze_candidates
from ai_invest.analysis.scoring import score_assets
from ai_invest.data.crypto import fetch_crypto_universe
from ai_invest.data.stocks import fetch_stock_universe
from ai_invest.portfolio import propose_allocation
from ai_invest.report import render_report

console = Console()


@click.group()
def cli() -> None:
    """AI-assisted research tool for crypto and stocks."""


@cli.command()
@click.option(
    "--asset-class",
    type=click.Choice(["crypto", "stocks", "both"]),
    default="both",
    help="Which asset universe to screen.",
)
@click.option(
    "--budget",
    type=float,
    default=100.0,
    help="Test portfolio size in USD.",
)
@click.option(
    "--top-n",
    type=int,
    default=8,
    help="Top N candidates per asset class to forward to Claude.",
)
@click.option(
    "--ai/--no-ai",
    default=True,
    help="Whether to call Claude for qualitative analysis.",
)
@click.option(
    "--model",
    type=str,
    default="claude-opus-4-7",
    help="Anthropic model id.",
)
def research(
    asset_class: Literal["crypto", "stocks", "both"],
    budget: float,
    top_n: int,
    ai: bool,
    model: str,
) -> None:
    """Screen the universe and propose an allocation for the given budget."""
    _print_disclaimer()

    if ai and not os.getenv("ANTHROPIC_API_KEY"):
        console.print(
            "[red]ANTHROPIC_API_KEY is not set. Run with --no-ai or export the key.[/red]"
        )
        sys.exit(1)

    crypto_scored = []
    stocks_scored = []

    if asset_class in ("crypto", "both"):
        with console.status("Fetching crypto universe (CoinGecko top 100)..."):
            crypto_assets = fetch_crypto_universe()
        with console.status(f"Scoring {len(crypto_assets)} crypto assets..."):
            crypto_scored = score_assets(crypto_assets)
        console.print(f"[green]Scored {len(crypto_scored)} crypto assets.[/green]")

    if asset_class in ("stocks", "both"):
        with console.status("Fetching stocks universe (S&P 500)..."):
            stock_assets = fetch_stock_universe()
        with console.status(f"Scoring {len(stock_assets)} stocks..."):
            stocks_scored = score_assets(stock_assets)
        console.print(f"[green]Scored {len(stocks_scored)} stocks.[/green]")

    top_crypto = crypto_scored[:top_n]
    top_stocks = stocks_scored[:top_n]
    candidates = top_crypto + top_stocks
    candidates.sort(key=lambda a: a.score, reverse=True)

    if not candidates:
        console.print("[red]No candidates produced. Check data sources.[/red]")
        sys.exit(1)

    ai_notes: dict[str, dict] = {}
    if ai:
        console.print(
            f"\n[bold]Asking Claude ({model}) for qualitative analysis on top {len(candidates)} candidates...[/bold]"
        )
        ai_notes = analyze_candidates(candidates, model=model)

    allocation = propose_allocation(candidates, ai_notes, budget=budget)
    render_report(
        candidates=candidates,
        ai_notes=ai_notes,
        allocation=allocation,
        budget=budget,
        console=console,
    )


def _print_disclaimer() -> None:
    console.print(
        "[yellow bold]This tool produces research, not trade orders. "
        "You can lose your entire balance. Read the README before using.[/yellow bold]\n"
    )


def main() -> None:
    cli()


if __name__ == "__main__":
    main()
