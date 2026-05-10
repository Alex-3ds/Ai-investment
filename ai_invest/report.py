from __future__ import annotations

from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from ai_invest.data.types import ScoredAsset
from ai_invest.portfolio import Position


def render_report(
    candidates: list[ScoredAsset],
    ai_notes: dict[str, dict[str, Any]],
    allocation: list[Position],
    budget: float,
    console: Console,
) -> None:
    _render_candidates_table(candidates, ai_notes, console)
    if ai_notes:
        _render_ai_section(candidates, ai_notes, console)
    _render_allocation(allocation, budget, console)
    _render_footer(console)


def _render_candidates_table(
    candidates: list[ScoredAsset],
    ai_notes: dict[str, dict[str, Any]],
    console: Console,
) -> None:
    table = Table(title="Top candidates (quant + AI screen)", show_lines=False)
    table.add_column("Symbol", style="cyan", no_wrap=True)
    table.add_column("Class", style="magenta", no_wrap=True)
    table.add_column("Score", justify="right")
    table.add_column("Price", justify="right")
    table.add_column("30d %", justify="right")
    table.add_column("RSI", justify="right")
    table.add_column("vs SMA200", justify="right")
    table.add_column("AI rec", style="green")

    for c in candidates:
        ind = c.indicators
        note = ai_notes.get(c.symbol) or ai_notes.get(c.symbol.upper()) or {}
        rec = note.get("recommendation", "-")
        rec_style = {"buy": "bold green", "watch": "yellow", "skip": "red"}.get(rec, "white")
        table.add_row(
            c.symbol,
            c.asset_class,
            f"{c.score:.0f}",
            _fmt_price(ind["price"]),
            _fmt_pct(ind.get("return_30d_pct")),
            f"{ind.get('rsi14', float('nan')):.0f}",
            _fmt_pct(ind.get("price_vs_sma200_pct")),
            f"[{rec_style}]{rec}[/{rec_style}]",
        )
    console.print(table)


def _render_ai_section(
    candidates: list[ScoredAsset],
    ai_notes: dict[str, dict[str, Any]],
    console: Console,
) -> None:
    console.print("\n[bold]Claude analysis[/bold]")
    for c in candidates:
        note = ai_notes.get(c.symbol) or ai_notes.get(c.symbol.upper())
        if not note:
            continue
        bull = note.get("bull_case", "")
        bear = note.get("bear_case", "")
        risk = note.get("key_risk", "")
        conf = note.get("confidence", "-")
        rec = note.get("recommendation", "-")
        body = (
            f"[bold green]Bull:[/bold green] {bull}\n"
            f"[bold red]Bear:[/bold red] {bear}\n"
            f"[bold]Key risk:[/bold] {risk}\n"
            f"[bold]Confidence:[/bold] {conf}    [bold]Rec:[/bold] {rec}"
        )
        console.print(
            Panel(
                body,
                title=f"{c.symbol} ({c.asset_class}) — quant {c.score:.0f}",
                border_style="blue",
            )
        )


def _render_allocation(allocation: list[Position], budget: float, console: Console) -> None:
    if not allocation:
        console.print("\n[yellow]No allocation produced.[/yellow]")
        return
    table = Table(title=f"Proposed allocation for ${budget:.0f}", show_lines=False)
    table.add_column("Symbol", style="cyan")
    table.add_column("Class")
    table.add_column("Weight", justify="right")
    table.add_column("$ amount", justify="right")
    table.add_column("Price", justify="right")
    table.add_column("Rationale")
    for p in allocation:
        table.add_row(
            p.symbol,
            p.asset_class,
            f"{p.weight_pct:.1f}%",
            f"${p.dollar_amount:.2f}",
            _fmt_price(p.price),
            _truncate(p.rationale, 80),
        )
    console.print(table)


def _render_footer(console: Console) -> None:
    console.print(
        "\n[dim]Reminders:[/dim]\n"
        "[dim]  - At $100, broker/exchange fees and spreads can be 1-3%+ per trade. Concentrate, don't over-diversify.[/dim]\n"
        "[dim]  - Recommendations are research, not advice. Verify on your platform before placing any order.[/dim]\n"
        "[dim]  - Re-run periodically; technicals change daily.[/dim]"
    )


def _fmt_price(x: float) -> str:
    if x >= 1000:
        return f"${x:,.0f}"
    if x >= 1:
        return f"${x:,.2f}"
    return f"${x:.4f}"


def _fmt_pct(x: float | None) -> str:
    if x is None or x != x:
        return "-"
    color = "green" if x >= 0 else "red"
    return f"[{color}]{x:+.1f}%[/{color}]"


def _truncate(s: str, n: int) -> str:
    if len(s) <= n:
        return s
    return s[: n - 1] + "…"
