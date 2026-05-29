"""Command-line interface for the URL shortener, built with Typer + Rich."""

from __future__ import annotations

import sys
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from . import service
from .config import get_settings
from .db import get_session, init_db
from .service import ShortenerError

# Prefer UTF-8 so output never crashes on legacy Windows consoles.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    except (AttributeError, ValueError):
        pass

app = typer.Typer(
    help="Shorten URLs and track their clicks.",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()
err_console = Console(stderr=True)


def _short_url(code: str) -> str:
    return f"{get_settings().base_url}/{code}"


@app.command()
def shorten(
    url: str = typer.Argument(..., help="The long URL to shorten."),
    alias: Optional[str] = typer.Option(
        None, "--alias", "-a", help="A custom short code instead of a generated one."
    ),
) -> None:
    """Create a short link for a URL."""
    init_db()
    with next_session() as session:
        try:
            link = service.create_link(session, url, alias=alias)
        except ShortenerError as exc:
            err_console.print(f"[red]{exc}[/red]")
            raise typer.Exit(code=1)
        console.print(f"[green]Short link:[/green] {_short_url(link.code)}")
        console.print(f"[dim]→ {link.target_url}[/dim]")


@app.command(name="list")
def list_links() -> None:
    """List all short links with their click counts."""
    init_db()
    with next_session() as session:
        rows = service.list_links(session)
    if not rows:
        console.print("[dim]No links yet. Create one with 'urlshort shorten <url>'.[/dim]")
        return
    table = Table(title="Short links")
    table.add_column("Code", style="cyan")
    table.add_column("Target")
    table.add_column("Clicks", justify="right", style="green")
    table.add_column("Custom", justify="center")
    for r in rows:
        target = r.link.target_url
        if len(target) > 50:
            target = target[:47] + "…"
        table.add_row(r.link.code, target, str(r.total_clicks), "yes" if r.link.is_custom else "")
    console.print(table)


@app.command()
def info(code: str = typer.Argument(..., help="The short code to inspect.")) -> None:
    """Show details and click stats for a single short link."""
    init_db()
    with next_session() as session:
        stats = service.get_stats(session, code)
    if stats is None:
        err_console.print(f"[red]No link with code {code!r}.[/red]")
        raise typer.Exit(code=1)
    table = Table(show_header=False, title=f"Link {code}")
    table.add_column("Field", style="cyan")
    table.add_column("Value")
    table.add_row("Short URL", _short_url(stats.link.code))
    table.add_row("Target", stats.link.target_url)
    table.add_row("Clicks", str(stats.total_clicks))
    table.add_row("Last clicked", str(stats.last_clicked) if stats.last_clicked else "never")
    table.add_row("Created", str(stats.link.created_at))
    table.add_row("Custom alias", "yes" if stats.link.is_custom else "no")
    console.print(table)


@app.command()
def delete(code: str = typer.Argument(..., help="The short code to delete.")) -> None:
    """Delete a short link (and its click history)."""
    init_db()
    with next_session() as session:
        if not service.delete_link(session, code):
            err_console.print(f"[red]No link with code {code!r}.[/red]")
            raise typer.Exit(code=1)
    console.print(f"[green]Deleted[/green] {code}.")


@app.command()
def stats() -> None:
    """Show a summary across all links."""
    init_db()
    with next_session() as session:
        rows = service.list_links(session)
    total_links = len(rows)
    total_clicks = sum(r.total_clicks for r in rows)
    table = Table(title="Summary", show_header=False)
    table.add_column("Metric", style="cyan")
    table.add_column("Value", justify="right")
    table.add_row("Total links", str(total_links))
    table.add_row("Total clicks", str(total_clicks))
    if rows:
        top = max(rows, key=lambda r: r.total_clicks)
        table.add_row("Most clicked", f"{top.link.code} ({top.total_clicks})")
    console.print(table)


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1", "--host", help="Address to bind."),
    port: int = typer.Option(8000, "--port", help="Port to listen on."),
) -> None:
    """Launch the web UI + redirect server."""
    from .web.app import run

    console.print(f"[green]Serving the URL shortener at[/green] http://{host}:{port}")
    console.print("[dim]Press Ctrl+C to stop.[/dim]")
    run(host=host, port=port)


# A small context-manager wrapper around the get_session generator so CLI
# commands can use `with`.
class _SessionCtx:
    def __enter__(self):
        self._gen = get_session()
        return next(self._gen)

    def __exit__(self, *exc):
        self._gen.close()


def next_session() -> "_SessionCtx":
    return _SessionCtx()


if __name__ == "__main__":
    app()
