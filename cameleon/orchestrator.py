import importlib
import time
from datetime import datetime, timezone

from cameleon.core.db import save_run
from cameleon.core.external import current_run_id
from cameleon.core.models import Run, StageResult, TaskSpec

STAGES: list[tuple[str, str]] = [
    ("intake",      "cameleon.stages._01_intake"),
    ("roadmap",     "cameleon.stages._02_roadmap"),
    ("dryrun",      "cameleon.stages._03_dryrun"),
    ("toolkit",     "cameleon.stages._04_toolkit"),
    ("bridge",      "cameleon.stages._05_bridge"),
    ("devsandbox",  "cameleon.stages._06_devsandbox"),
    ("review",      "cameleon.stages._07_review"),
    ("staging",     "cameleon.stages._08_staging"),
    ("harden",      "cameleon.stages._09_harden"),
    ("approval",    "cameleon.stages._10_approval"),
    ("deploy",      "cameleon.stages._11_deploy"),
    ("watchdog",    "cameleon.stages._12_watchdog"),
]

# Maps each stage name to the state key it owns, and whether to wrap plain values in a dict.
# Value is either a key string (state[key] is already a dict) or a callable (state) -> dict.
_STAGE_OUTPUT: dict = {
    "intake":     "intake",
    "roadmap":    lambda s: {"checklist": s.get("roadmap", "")},
    "dryrun":     "dryrun",
    "toolkit":    "toolkit",
    "bridge":     "bridge",
    "devsandbox": "sandbox",
    "review":     "review",
    "staging":    "staging",
    "harden":     "harden",
    "approval":   "approval",
    "deploy":     "deploy",
    "watchdog":   "watchdog",
}


def _extract_output(name: str, state: dict) -> dict:
    spec = _STAGE_OUTPUT.get(name)
    if spec is None:
        return {}
    if callable(spec):
        return spec(state)
    return dict(state.get(spec, {}))


async def run_task(task: TaskSpec) -> Run:
    run = Run(task=task, final_status="running")
    await save_run(run)

    # Light win (a): make run_id available to external_call via contextvar
    token = current_run_id.set(str(run.id))
    try:
        state: dict = {"task": task}

        for name, module_path in STAGES:
            mod = importlib.import_module(module_path)
            start = time.perf_counter()
            try:
                state = await mod.run(state)
                elapsed_ms = int((time.perf_counter() - start) * 1000)
                output = _extract_output(name, state)
                stage_status = (
                    "needs_clarification"
                    if output.get("status") == "needs_clarification"
                    else "pass"
                )
                run.stages.append(
                    StageResult(
                        stage=name,
                        status=stage_status,
                        elapsed_ms=elapsed_ms,
                        output=output,
                        reasoning=output.get("reasoning", ""),
                    )
                )
                if stage_status == "needs_clarification":
                    state["clarification"] = {
                        "stage": name,
                        "reasoning": output.get("reasoning", ""),
                    }
                    run.final_status = "needs_clarification"
                    run.finished_at = datetime.now(timezone.utc)
                    run.artifact = state["clarification"]
                    await save_run(run)
                    return run
            except Exception as exc:
                elapsed_ms = int((time.perf_counter() - start) * 1000)
                run.stages.append(
                    StageResult(
                        stage=name,
                        status="fail",
                        elapsed_ms=elapsed_ms,
                        error=f"{type(exc).__name__}: {exc}",
                    )
                )
                run.final_status = "failed"
                run.finished_at = datetime.now(timezone.utc)
                await save_run(run)
                return run

        run.final_status = "deployed"
        run.finished_at = datetime.now(timezone.utc)
        run.artifact = state.get("deploy", {})
        await save_run(run)
        return run
    finally:
        current_run_id.reset(token)
