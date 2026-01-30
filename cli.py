#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Command-line interface for RealitySync Debugger.

Provides commands for capturing, listing, and cleaning debug sessions.
"""

import asyncio
import sys
import io
from pathlib import Path
from typing import Optional

# Force UTF-8 encoding for stdout/stderr to ensure Unicode support
if sys.platform == 'win32':
    # On Windows, reconfigure stdout/stderr to use UTF-8
    if sys.stdout.encoding != 'utf-8':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    if sys.stderr.encoding != 'utf-8':
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from .config import DebugConfig
from .debugger import RealitySyncDebugger
from .storage.manager import StorageManager


console = Console()


def print_banner():
    """Print the RealitySync banner."""
    banner = """
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║   ██████╗ ███████╗ █████╗ ██╗     ██╗████████╗██╗   ██╗       ║
║   ██╔══██╗██╔════╝██╔══██╗██║     ██║╚══██╔══╝╚██╗ ██╔╝       ║
║   ██████╔╝█████╗  ███████║██║     ██║   ██║    ╚████╔╝        ║
║   ██╔══██╗██╔══╝  ██╔══██║██║     ██║   ██║     ╚██╔╝         ║
║   ██║  ██║███████╗██║  ██║███████╗██║   ██║      ██║          ║
║   ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝╚══════╝╚═╝   ╚═╝      ╚═╝          ║
║                                                               ║
║            ███████╗██╗   ██╗███╗   ██╗ ██████╗                ║
║            ██╔════╝╚██╗ ██╔╝████╗  ██║██╔════╝                ║
║            ███████╗ ╚████╔╝ ██╔██╗ ██║██║                     ║
║            ╚════██║  ╚██╔╝  ██║╚██╗██║██║                     ║
║            ███████║   ██║   ██║ ╚████║╚██████╗                ║
║            ╚══════╝   ╚═╝   ╚═╝  ╚═══╝ ╚═════╝                ║
║                                                               ║
║         Human-in-the-Loop Web Debugging Tool v1.0             ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
    """
    console.print(banner, style="bold cyan")


@click.group()
@click.version_option(version="1.0.0", prog_name="RealitySync")
def cli():
    """RealitySync Debugger - Human-in-the-Loop Web Debugging Tool"""
    pass


@cli.command()
@click.argument("url")
@click.option(
    "--duration", "-d",
    default=300,
    type=int,
    help="Maximum recording duration in seconds (default: 300)"
)
@click.option(
    "--output", "-o",
    default=".debug_sessions",
    type=click.Path(),
    help="Output directory for debug sessions"
)
@click.option(
    "--browser", "-b",
    default="chromium",
    type=click.Choice(["chromium", "firefox", "webkit"]),
    help="Browser to use (default: chromium)"
)
@click.option(
    "--headless/--no-headless",
    default=False,
    help="Run browser in headless mode"
)
@click.option(
    "--width", "-w",
    default=1920,
    type=int,
    help="Viewport width (default: 1920)"
)
@click.option(
    "--height", "-h",
    default=1080,
    type=int,
    help="Viewport height (default: 1080)"
)
@click.option(
    "--fps",
    default=30,
    type=int,
    help="Video frames per second (default: 30)"
)
def capture(
    url: str,
    duration: int,
    output: str,
    browser: str,
    headless: bool,
    width: int,
    height: int,
    fps: int,
):
    """
    Capture a debug session for the given URL.

    Example:
        realitysync capture http://localhost:5173 --duration 60
    """
    print_banner()

    # Build configuration
    config = DebugConfig(
        target_url=url,
        duration_seconds=duration,
        session_dir=Path(output),
    )
    config.browser.browser_type = browser
    config.browser.headless = headless
    config.video.width = width
    config.video.height = height
    config.video.fps = fps

    console.print(Panel.fit(
        f"[bold]Target URL:[/bold] {url}\n"
        f"[bold]Browser:[/bold] {browser}\n"
        f"[bold]Viewport:[/bold] {width}x{height}\n"
        f"[bold]FPS:[/bold] {fps}\n"
        f"[bold]Max Duration:[/bold] {duration}s",
        title="Session Configuration",
        border_style="green",
    ))

    console.print("\n[yellow]Starting debug session...[/yellow]")
    console.print("[dim]Press ESC in the browser or Ctrl+C to stop recording.[/dim]\n")

    # Run the debugger with proper cleanup
    async def run_capture():
        debugger = RealitySyncDebugger(config)
        session_dir = None

        try:
            # Register stop on Ctrl+C
            import signal
            def handle_sigint(signum, frame):
                console.print("\n[yellow]Ctrl+C detected - stopping session...[/yellow]")
                if debugger.is_running:
                    debugger.request_stop()

            # Set signal handler (works on Windows with some limitations)
            old_handler = signal.signal(signal.SIGINT, handle_sigint)

            try:
                session_dir = await debugger.run()
            finally:
                # Restore old signal handler
                signal.signal(signal.SIGINT, old_handler)

            return session_dir

        except KeyboardInterrupt:
            console.print("\n[yellow]Aborted![/yellow]")
            # Ensure data is saved even on Ctrl+C
            if debugger.is_running:
                try:
                    session_dir = await debugger.stop()
                    console.print("[green]Session data saved despite interruption.[/green]")
                except Exception as e:
                    console.print(f"[red]Failed to save data: {e}[/red]")
            return session_dir

        except Exception as e:
            console.print(f"\n[red]Error: {e}[/red]")
            if debugger.is_running:
                try:
                    session_dir = await debugger.stop()
                except:
                    pass
            raise

    try:
        session_dir = asyncio.run(run_capture())

        if session_dir:
            # Print success message
            console.print(Panel.fit(
                f"[bold green]Session saved successfully![/bold green]\n\n"
                f"[bold]Location:[/bold] {session_dir}\n\n"
                f"[bold]To analyze with Claude Code:[/bold]\n"
                f'[cyan]".debug_sessions/{session_dir.name} 폴더를 분석해줘"[/cyan]',
                title="Complete",
                border_style="green",
            ))
        else:
            console.print("[yellow]Session ended without saving data.[/yellow]")

    except KeyboardInterrupt:
        # Final catch for Ctrl+C
        console.print("\n[yellow]Terminated by user.[/yellow]")

    except Exception as e:
        console.print(f"[red]Failed to capture session: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.option(
    "--dir", "-d",
    default=".debug_sessions",
    type=click.Path(),
    help="Debug sessions directory"
)
def list(dir: str):
    """List all debug sessions."""
    storage = StorageManager(Path(dir), None)
    sessions = storage.list_sessions()

    if not sessions:
        console.print("[yellow]No debug sessions found.[/yellow]")
        return

    table = Table(title="Debug Sessions")
    table.add_column("Session ID", style="cyan")
    table.add_column("Created", style="green")
    table.add_column("Size", justify="right")
    table.add_column("Manifest", justify="center")

    for session in sessions:
        created = session["created_at"].strftime("%Y-%m-%d %H:%M:%S")
        size = f"{session['size_mb']:.1f} MB"
        manifest = "✓" if session["has_manifest"] else "✗"
        table.add_row(
            session["id"],
            created,
            size,
            manifest,
        )

    console.print(table)

    # Print total size
    total = storage.get_total_size()
    console.print(f"\n[dim]Total: {total['session_count']} sessions, {total['total_mb']:.1f} MB[/dim]")


@cli.command()
@click.option(
    "--dir", "-d",
    default=".debug_sessions",
    type=click.Path(),
    help="Debug sessions directory"
)
@click.option(
    "--older-than",
    type=str,
    help="Remove sessions older than (e.g., '7d', '24h')"
)
@click.option(
    "--keep",
    type=int,
    default=5,
    help="Number of recent sessions to keep (default: 5)"
)
@click.option(
    "--all", "remove_all",
    is_flag=True,
    help="Remove all sessions"
)
@click.option(
    "--yes", "-y",
    is_flag=True,
    help="Skip confirmation"
)
def clean(
    dir: str,
    older_than: Optional[str],
    keep: int,
    remove_all: bool,
    yes: bool,
):
    """Clean up old debug sessions."""
    from ..config import StorageConfig

    config = StorageConfig(max_sessions=keep)
    storage = StorageManager(Path(dir), config)
    sessions = storage.list_sessions()

    if not sessions:
        console.print("[yellow]No debug sessions found.[/yellow]")
        return

    # Determine what to clean
    to_remove = []

    if remove_all:
        to_remove = sessions
    elif older_than:
        # Parse age string (e.g., "7d", "24h")
        import re
        match = re.match(r"(\d+)([dh])", older_than)
        if match:
            value = int(match.group(1))
            unit = match.group(2)
            if unit == "d":
                days = value
            else:  # hours
                days = value / 24

            from datetime import datetime, timedelta
            cutoff = datetime.now() - timedelta(days=days)
            to_remove = [s for s in sessions if s["created_at"] < cutoff]
        else:
            console.print(f"[red]Invalid age format: {older_than}. Use format like '7d' or '24h'[/red]")
            return
    else:
        # Keep N most recent
        if len(sessions) > keep:
            to_remove = sessions[keep:]

    if not to_remove:
        console.print("[green]Nothing to clean up.[/green]")
        return

    # Show what will be removed
    console.print(f"[yellow]Will remove {len(to_remove)} session(s):[/yellow]")
    for session in to_remove:
        console.print(f"  - {session['id']} ({session['size_mb']:.1f} MB)")

    # Confirm
    if not yes:
        if not click.confirm("Proceed with cleanup?"):
            console.print("[yellow]Cancelled.[/yellow]")
            return

    # Remove sessions
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Cleaning up...", total=len(to_remove))

        for session in to_remove:
            storage.delete_session(session["id"])
            progress.advance(task)

    console.print(f"[green]Removed {len(to_remove)} session(s).[/green]")


@cli.command()
@click.argument("session_id", required=False)
@click.option(
    "--dir", "-d",
    default=".debug_sessions",
    type=click.Path(),
    help="Debug sessions directory"
)
def show(session_id: Optional[str], dir: str):
    """Show details of a debug session."""
    storage = StorageManager(Path(dir), None)

    if session_id:
        session_dir = storage.get_session(session_id)
    else:
        session_dir = storage.get_latest_session()
        if session_dir:
            session_id = session_dir.name

    if not session_dir:
        console.print("[red]Session not found.[/red]")
        return

    # Read manifest if exists
    manifest_path = session_dir / "manifest.json"
    if manifest_path.exists():
        import json
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)

        console.print(Panel.fit(
            f"[bold]Session ID:[/bold] {manifest['session_id']}\n"
            f"[bold]Created:[/bold] {manifest['created_at']}\n"
            f"[bold]URL:[/bold] {manifest['target_url']}\n"
            f"[bold]Browser:[/bold] {manifest['browser']}\n"
            f"[bold]Duration:[/bold] {manifest['summary']['total_duration_ms'] / 1000:.1f}s\n\n"
            f"[bold]User Interactions:[/bold]\n"
            f"  Clicks: {manifest['summary']['total_clicks']}\n"
            f"  Keystrokes: {manifest['summary']['total_keystrokes']}\n"
            f"  Scrolls: {manifest['summary']['total_scrolls']}\n\n"
            f"[bold]Logs:[/bold]\n"
            f"  Console Logs: {manifest['summary']['console_logs']}\n"
            f"  Warnings: {manifest['summary']['console_warnings']}\n"
            f"  [red]Errors: {manifest['summary']['console_errors']}[/red]\n\n"
            f"[bold]Network:[/bold]\n"
            f"  Requests: {manifest['summary']['network_requests']}\n"
            f"  [red]Failed: {manifest['summary']['failed_requests']}[/red]\n\n"
            f"[bold]WebSocket:[/bold]\n"
            f"  Connections: {manifest['summary']['websocket_connections']}\n"
            f"  Messages: {manifest['summary']['websocket_messages']}",
            title=f"Session: {session_id}",
            border_style="cyan",
        ))

        # List files
        console.print("\n[bold]Files:[/bold]")
        for file_type, file_path in manifest.get("files", {}).items():
            full_path = session_dir / file_path
            if full_path.exists():
                size = full_path.stat().st_size / 1024
                console.print(f"  [green]✓[/green] {file_path} ({size:.1f} KB)")
            else:
                console.print(f"  [red]✗[/red] {file_path} (missing)")

    else:
        console.print(f"[yellow]Session {session_id} has no manifest.json[/yellow]")

        # List files anyway
        console.print("\n[bold]Files:[/bold]")
        for f in session_dir.rglob("*"):
            if f.is_file():
                rel_path = f.relative_to(session_dir)
                size = f.stat().st_size / 1024
                console.print(f"  {rel_path} ({size:.1f} KB)")


@cli.command()
def install():
    """Install Playwright browsers."""
    console.print("[yellow]Installing Playwright browsers...[/yellow]")

    import subprocess
    result = subprocess.run(
        [sys.executable, "-m", "playwright", "install", "chromium"],
        capture_output=True,
        text=True,
    )

    if result.returncode == 0:
        console.print("[green]Playwright browsers installed successfully![/green]")
    else:
        console.print(f"[red]Failed to install browsers: {result.stderr}[/red]")
        sys.exit(1)


def main():
    """Entry point for the CLI."""
    cli()


if __name__ == "__main__":
    main()
