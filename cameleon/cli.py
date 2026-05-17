import asyncio

import typer
from rich.console import Console
from rich.table import Table

from cameleon.core.db import init_db, list_recent_runs
from cameleon.core.models import TaskSpec
from cameleon.orchestrator import run_task

app = typer.Typer(help="Cameleon AI pipeline runner")
console = Console()


@app.callback()
def _main() -> None:
    pass


def _run(goal: str) -> None:
    async def _main() -> None:
        await init_db()
        task = TaskSpec(goal=goal)
        console.print(f"[bold]Running:[/bold] {goal}")
        run = await run_task(task)
        for stage in run.stages:
            icon = "✅" if stage.status == "pass" else "❌"
            console.print(f"  {icon} {stage.stage} ({stage.elapsed_ms}ms)")
        status_color = "green" if run.final_status == "deployed" else "red"
        console.print(f"\n[bold {status_color}]{run.final_status}[/bold {status_color}]")

    asyncio.run(_main())


@app.command()
def run(goal: str = typer.Argument(..., help="Goal for the pipeline to execute")) -> None:
    _run(goal)


@app.command()
def recent() -> None:
    """Print a rich table of the last 10 runs from the DB."""
    async def _main() -> None:
        await init_db()
        runs = await list_recent_runs(10)
        table = Table(title="Recent Runs", show_lines=True)
        table.add_column("ID", style="cyan", no_wrap=True)
        table.add_column("Goal")
        table.add_column("Status", style="bold")
        table.add_column("Started At")
        for r in runs:
            status_style = "green" if r["final_status"] == "deployed" else "red"
            table.add_row(
                r["id"],
                r["goal"][:60],
                f"[{status_style}]{r['final_status']}[/{status_style}]",
                r["started_at"],
            )
        console.print(table)

    asyncio.run(_main())
