import asyncio

import typer
from rich.console import Console

from cameleon.core.db import init_db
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
