import os
import sys
import click
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()


def get_root(path: str = None) -> Path:
    """Get the data root directory"""
    if path:
        return Path(path).resolve()
    return Path(os.environ.get("PERSONA_DATA_DIR", "./persona_data")).resolve()


@click.group()
@click.version_option(version="1.1.0", prog_name="persona")
def cli():
    """Agent-Persona OS - AI Personality Core

    A production-grade digital persona operating system for AI agents.
    """
    pass


# ============ Init Command ============
@cli.command()
@click.option("--path", default=None, help="Data directory path")
@click.option("--mode", default="interactive", type=click.Choice(["interactive", "minimal"]),
              help="Initialization mode")
def init(path, mode):
    """Initialize a new persona data directory"""
    from persona.core.templates import generate_initial_structure
    from persona.core.security import SecurityManager
    from persona.core.models import IdentityCore
    from persona.core.manifest import ManifestManager

    root = get_root(path)

    if (root / "CORE" / "BELIEFS.json").exists():
        console.print("[yellow]Persona already initialized at this location.[/yellow]")
        return

    console.print(Panel.fit(
        "[bold blue]Agent-Persona OS v1.1.0[/bold blue]\n"
        "Initializing your digital persona...",
        border_style="blue"
    ))

    # Generate directory structure
    generate_initial_structure(root)
    console.print("[green]✓[/green] Directory structure created")

    # Generate security keys
    security = SecurityManager(root)
    security.generate_all_keys()
    console.print("[green]✓[/green] Security keys generated (RSA + Fernet)")

    if mode == "minimal":
        # Auto-generate default persona
        core = IdentityCore(
            name="Default User",
            core_values=["Integrity", "Curiosity", "Kindness"],
            absolute_boundaries=["Never lie", "Never cause harm"],
        )
        security.save_immutable_core(core)

        manifest = ManifestManager(root).read()
        ManifestManager(root).write(manifest)

        console.print("[green]✓[/green] Default persona created (minimal mode)")
        console.print()
        console.print(f"[bold]Data directory:[/bold] {root}")
        console.print("[bold]Next steps:[/bold]")
        console.print("  1. Run [cyan]persona web[/cyan] to open the dashboard")
        console.print("  2. Customize your beliefs and boundaries")
        console.print("  3. Export to your favorite AI platform")
        return

    # Interactive mode
    console.print()
    console.print("[bold]Let's set up your L0 identity anchor (immutable core).[/bold]")
    console.print()

    name = click.prompt("What is your name?", type=str)

    console.print()
    console.print("[dim]Enter up to 5 core values that define you (one per line).[/dim]")
    console.print("[dim]Press Enter on an empty line when done.[/dim]")
    core_values = []
    for i in range(5):
        val = click.prompt(f"  Core value #{i+1}", default="", show_default=False)
        if not val:
            break
        core_values.append(val)

    if not core_values:
        core_values = ["Integrity", "Curiosity"]

    console.print()
    console.print("[dim]Enter up to 3 absolute boundaries that can never be crossed.[/dim]")
    console.print("[dim]Press Enter on an empty line when done.[/dim]")
    boundaries = []
    for i in range(3):
        b = click.prompt(f"  Boundary #{i+1}", default="", show_default=False)
        if not b:
            break
        boundaries.append(b)

    if not boundaries:
        boundaries = ["Never lie"]

    # Save identity
    core = IdentityCore(
        name=name,
        core_values=core_values,
        absolute_boundaries=boundaries,
    )
    security.save_immutable_core(core)

    manifest = ManifestManager(root).read()
    ManifestManager(root).write(manifest)

    console.print()
    console.print("[green bold]✓ Persona initialized successfully![/green bold]")
    console.print()
    console.print(f"[bold]Data directory:[/bold] {root}")
    console.print(f"[bold]Your L0 anchor:[/bold] {name}")
    console.print(f"[bold]Core values:[/bold] {', '.join(core_values)}")
    console.print()
    console.print("[bold]Next steps:[/bold]")
    console.print("  1. Run [cyan]persona web[/cyan] to open the dashboard")
    console.print("  2. Add your beliefs and memories")
    console.print("  3. Build your style fingerprint")


# ============ Evolve Command ============
@cli.command()
@click.option("--path", default=None, help="Data directory path")
@click.option("--source", default="./notes", help="Source directory for evolution")
@click.option("--watch", is_flag=True, help="Watch for file changes continuously")
def evolve(path, source, watch):
    """Evolve persona from text notes and sources"""
    from persona.evolution.diff_engine import DiffEngine

    root = get_root(path)
    source_path = Path(source).resolve()

    if not source_path.exists():
        console.print(f"[yellow]Source directory not found: {source_path}[/yellow]")
        console.print("[dim]Create the directory and add some .md or .txt files to evolve your persona.[/dim]")
        return

    engine = DiffEngine(root)

    if watch:
        from persona.evolution.watcher import EvolutionWatcher
        console.print(f"[bold]Watching for changes in:[/bold] {source_path}")
        console.print("[dim]Press Ctrl+C to stop watching.[/dim]")
        watcher = EvolutionWatcher(root, source_path)
        watcher.start()
        try:
            import time
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            console.print("\n[yellow]Stopping watcher...[/yellow]")
            watcher.stop()
    else:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Scanning sources for evolution...", total=None)
            patches = engine.scan_and_diff(source_path)
            progress.update(task, completed=True)

        if patches:
            console.print(f"[green]✓[/green] Generated {len(patches)} evolution proposal(s)")
            console.print()
            console.print("[bold]Pending diffs:[/bold]")
            for p in patches:
                console.print(f"  • [{p.operation}] {p.target_belief_id}")
            console.print()
            console.print("Run [cyan]persona diff list[/cyan] to see details.")
            console.print("Run [cyan]persona diff approve <id>[/cyan] to approve changes.")
        else:
            console.print("[dim]No new evolution proposals generated.[/dim]")


# ============ Diff Command Group ============
@cli.group()
def diff():
    """Manage evolution diffs / proposals"""
    pass


@diff.command("list")
@click.option("--path", default=None, help="Data directory path")
def diff_list(path):
    """List pending evolution diffs"""
    from persona.evolution.diff_engine import DiffEngine

    root = get_root(path)
    engine = DiffEngine(root)
    patches = engine.list_pending()

    if not patches:
        console.print("[dim]No pending diffs. All good![/dim]")
        return

    table = Table(title="Pending Diffs", show_lines=True)
    table.add_column("ID", style="cyan", no_wrap=True)
    table.add_column("Operation", style="magenta")
    table.add_column("Target", style="green")
    table.add_column("Reason", style="dim")

    for p in patches:
        table.add_row(
            p.id[:12] + "...",
            p.operation,
            p.target_belief_id or "-",
            p.reason or "-",
        )

    console.print(table)


@diff.command("approve")
@click.argument("delta_id")
@click.option("--path", default=None, help="Data directory path")
def diff_approve(delta_id, path):
    """Approve a pending diff"""
    from persona.evolution.diff_engine import DiffEngine

    root = get_root(path)
    engine = DiffEngine(root)
    success = engine.approve_delta(delta_id)

    if success:
        console.print(f"[green]✓ Diff {delta_id} approved![/green]")
    else:
        console.print(f"[red]✗ Diff {delta_id} not found[/red]")


@diff.command("reject")
@click.argument("delta_id")
@click.option("--reason", default="", help="Rejection reason")
@click.option("--path", default=None, help="Data directory path")
def diff_reject(delta_id, reason, path):
    """Reject a pending diff"""
    from persona.evolution.diff_engine import DiffEngine

    root = get_root(path)
    engine = DiffEngine(root)
    success = engine.reject_delta(delta_id)

    if success:
        console.print(f"[green]✓ Diff {delta_id} rejected[/green]")
    else:
        console.print(f"[red]✗ Diff {delta_id} not found[/red]")


# ============ Mode Command ============
@cli.command()
@click.argument("mode_name", required=False)
@click.option("--set", "set_mode", is_flag=True, help="Set the active mode")
@click.option("--path", default=None, help="Data directory path")
def mode(mode_name, set_mode, path):
    """View or switch relational modes"""
    from persona.relational.modes import ModeManager

    root = get_root(path)
    manager = ModeManager(root)

    if mode_name and set_mode:
        success = manager.activate(mode_name)
        if success:
            console.print(f"[green]✓ Switched to mode: {mode_name}[/green]")
        else:
            console.print(f"[red]✗ Mode '{mode_name}' not found[/red]")
        return

    if mode_name:
        m = manager.get_mode(mode_name)
        if m:
            console.print(Panel.fit(
                f"[bold]{m.name}[/bold]\n"
                f"{m.description or 'No description'}\n\n"
                f"[dim]Tone shift: {m.tone_shift}[/dim]\n"
                f"[dim]Boundary looseness: {m.boundary_looseness}[/dim]",
                title="Mode Details",
                border_style="blue"
            ))
        else:
            console.print(f"[red]Mode '{mode_name}' not found[/red]")
        return

    # List all modes
    active = manager.get_active_mode()
    modes = manager.list_modes()

    table = Table(title="Relational Modes")
    table.add_column("Name", style="cyan")
    table.add_column("Description", style="dim")
    table.add_column("Status", style="green")

    for m in modes:
        status = "[bold green]● Active[/bold green]" if m.name == active else "  "
        table.add_row(m.name, m.description or "-", status)

    console.print(table)
    console.print(f"\n[dim]Use 'persona mode <name> --set' to switch modes[/dim]")


# ============ Memory Command Group ============
@cli.group()
def memory():
    """Manage persona memories"""
    pass


@memory.command("add")
@click.argument("content")
@click.option("--level", default="longterm", type=click.Choice(["core", "longterm", "session"]),
              help="Memory level")
@click.option("--path", default=None, help="Data directory path")
def memory_add(content, level, path):
    """Add a new memory"""
    from persona.memory.memory_store import MemoryStore

    root = get_root(path)
    store = MemoryStore(root)
    item = store.add_memory(content, level=level)

    console.print(f"[green]✓ Memory added ({level})[/green]")
    console.print(f"  ID: {item.id}")


@memory.command("list")
@click.option("--limit", default=20, help="Number of memories to show")
@click.option("--path", default=None, help="Data directory path")
def memory_list(limit, path):
    """List recent memories"""
    from persona.memory.memory_store import MemoryStore

    root = get_root(path)
    store = MemoryStore(root)
    memories = store.get_recent_memories(limit=limit)

    if not memories:
        console.print("[dim]No memories yet.[/dim]")
        return

    table = Table(title=f"Recent Memories ({len(memories)})")
    table.add_column("ID", style="cyan", no_wrap=True)
    table.add_column("Level", style="magenta")
    table.add_column("Content", style="green")
    table.add_column("Relevance", style="yellow")

    for m in memories:
        table.add_row(
            m.id[:10] + "...",
            m.level,
            m.content[:60] + "..." if len(m.content) > 60 else m.content,
            f"{m.self_relevance_score:.0%}",
        )

    console.print(table)


@memory.command("search")
@click.argument("query")
@click.option("--limit", default=10, help="Max results")
@click.option("--path", default=None, help="Data directory path")
def memory_search(query, limit, path):
    """Search memories"""
    from persona.memory.memory_store import MemoryStore

    root = get_root(path)
    store = MemoryStore(root)
    results = store.search_memories(query, limit=limit)

    if not results:
        console.print("[dim]No matching memories found.[/dim]")
        return

    console.print(f"[bold]Search results for:[/bold] {query}")
    console.print()
    for m in results:
        console.print(f"  [{m.level}] {m.content}")


# ============ Diagnose Command ============
@cli.command()
@click.option("--test", default="full", type=click.Choice(["full", "boundary", "consistency", "fingerprint", "integrity"]),
              help="Which test to run")
@click.option("--path", default=None, help="Data directory path")
def diagnose(test, path):
    """Run persona health diagnostics"""
    from persona.validation.tests import ValidationSuite

    root = get_root(path)
    validation = ValidationSuite(root)

    console.print(Panel.fit(
        "[bold blue]Persona Health Diagnostics[/bold blue]",
        border_style="blue"
    ))
    console.print()

    if test == "full":
        results = validation.run_test_suite()
    else:
        test_map = {
            "boundary": validation.test_boundary_defense,
            "consistency": validation.test_consistency,
            "fingerprint": validation.test_fingerprint,
            "integrity": validation.test_integrity,
        }
        result = test_map[test]()
        results = {test: result}

    table = Table(title="Test Results")
    table.add_column("Test", style="cyan")
    table.add_column("Score", style="yellow", justify="right")
    table.add_column("Detail", style="dim")

    total_score = 0
    for name, result in results.items():
        score_pct = f"{result.score:.0%}"
        if result.score >= 0.8:
            score_display = f"[green]{score_pct}[/green]"
        elif result.score >= 0.5:
            score_display = f"[yellow]{score_pct}[/yellow]"
        else:
            score_display = f"[red]{score_pct}[/red]"

        table.add_row(name, score_display, result.detail)
        total_score += result.score

    console.print(table)

    if len(results) > 1:
        overall = total_score / len(results)
        console.print()
        if overall >= 0.8:
            console.print(f"[bold green]Overall: {overall:.0%} — Excellent! Your persona is healthy.[/bold green]")
        elif overall >= 0.5:
            console.print(f"[bold yellow]Overall: {overall:.0%} — Good, but room for improvement.[/bold yellow]")
        else:
            console.print(f"[bold red]Overall: {overall:.0%} — Needs attention.[/bold red]")


# ============ Export Command ============
@cli.command()
@click.argument("fmt", type=click.Choice(["ollama", "claude", "cursor", "text"]))
@click.option("--output", "-o", default=None, help="Output file path")
@click.option("--mode", default=None, help="Mode to export")
@click.option("--path", default=None, help="Data directory path")
def export(fmt, output, mode, path):
    """Export persona to a platform format"""
    from persona.exporters.platform import get_exporter

    root = get_root(path)

    try:
        exporter = get_exporter(fmt, root)
        content = exporter.export(mode_name=mode)

        if output:
            output_path = Path(output)
            output_path.write_text(content, encoding="utf-8")
            console.print(f"[green]✓ Exported to {output_path}[/green]")
        else:
            # Print to stdout
            click.echo(content)

    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")


# ============ Chat Command ============
@cli.command()
@click.argument("message")
@click.option("--path", default=None, help="Data directory path")
@click.option("--mode", default=None, help="Mode to use")
def chat(message, path, mode):
    """Chat with your persona (requires LLM API key)"""
    from persona.core.runtime import PersonalityRuntime
    from persona.utils.llm import LLMClient

    root = get_root(path)
    runtime = PersonalityRuntime(root)
    client = LLMClient(root)

    system_prompt = runtime.build_system_prompt(mode_name=mode)
    response = client.chat_with_persona(message, system_prompt)

    console.print(Panel(response, title="Persona Response", border_style="green"))


# ============ Web Command ============
@cli.command()
@click.option("--path", default=None, help="Data directory path")
@click.option("--host", default="127.0.0.1", help="Host to bind to")
@click.option("--port", default=8765, help="Port to listen on")
@click.option("--open-browser/--no-open-browser", default=True, help="Open browser automatically")
def web(path, host, port, open_browser):
    """Start the web dashboard"""
    from persona.web.app import run_web

    root = get_root(path)

    console.print(Panel.fit(
        "[bold blue]Agent-Persona OS Web Dashboard[/bold blue]\n"
        f"Starting server at http://{host}:{port}",
        border_style="blue"
    ))
    console.print()
    console.print("[dim]Press Ctrl+C to stop the server.[/dim]")
    console.print()

    try:
        run_web(str(root), host=host, port=port, open_browser=open_browser)
    except KeyboardInterrupt:
        console.print("\n[yellow]Server stopped.[/yellow]")


# ============ Destroy Command ============
@cli.command()
@click.option("--path", default=None, help="Data directory path")
@click.option("--yes", is_flag=True, help="Skip confirmation")
def destroy(path, yes):
    """Permanently destroy all persona data (irreversible!)"""
    import shutil

    root = get_root(path)

    if not root.exists():
        console.print("[yellow]No persona data found at this location.[/yellow]")
        return

    if not yes:
        # Get persona name for confirmation
        try:
            from persona.core.security import SecurityManager
            security = SecurityManager(root)
            core = security.load_immutable_core()
            persona_name = core.name if core else "unknown"
        except Exception:
            persona_name = "unknown"

        console.print(f"[red bold]⚠ WARNING: This will PERMANENTLY DESTROY all persona data![/red bold]")
        console.print()
        console.print(f"  Data directory: {root}")
        console.print(f"  Persona name: {persona_name}")
        console.print()
        console.print("[dim]This action cannot be undone. All keys, memories, and beliefs will be lost.[/dim]")
        console.print()

        confirm = click.prompt(
            f"Type the persona name '{persona_name}' to confirm deletion",
            default=""
        )

        if confirm != persona_name:
            console.print("[yellow]Deletion cancelled.[/yellow]")
            return

    # Delete everything
    shutil.rmtree(root)
    console.print(f"[green]✓ All persona data at {root} has been destroyed.[/green]")


def main():
    """Entry point"""
    cli()


if __name__ == "__main__":
    main()
