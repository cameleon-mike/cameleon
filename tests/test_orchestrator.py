from unittest.mock import patch

from cameleon.core.db import load_run
from cameleon.core.models import TaskSpec
from cameleon.orchestrator import STAGES, run_task

# "add 2 and 3" with a concrete expected lets Review L2 verify the output and return
# "pass".  The old goal "test task" has no expected, so Review L2 emits
# needs_clarification → the orchestrator now halts at review (L2.1.3 change).
_SIMPLE_TASK = TaskSpec(goal="add 2 and 3", expected="A numeric result of 5.")


async def test_happy_path_12_stages_deployed():
    run = await run_task(_SIMPLE_TASK)
    assert run.final_status == "deployed"
    assert len(run.stages) == 12
    assert all(s.status == "pass" for s in run.stages)


async def test_run_persisted_and_loadable():
    run = await run_task(_SIMPLE_TASK)
    loaded = await load_run(run.id)
    assert loaded.id == run.id
    assert loaded.final_status == "deployed"
    assert len(loaded.stages) == 12


async def test_empty_goal_fails_at_intake():
    run = await run_task(TaskSpec(goal=""))
    assert run.final_status == "failed"
    assert len(run.stages) == 1
    assert run.stages[0].stage == "intake"
    assert run.stages[0].status == "fail"


def test_stage_list_length_is_12():
    assert len(STAGES) == 12


async def test_needs_clarification_halts_pipeline_and_is_retrievable():
    """A stage whose output dict carries status='needs_clarification' halts the pipeline.

    Asserts: (a) Run.final_status == 'needs_clarification' (not 'rejected'),
             (b) stages list stops at the halting stage — later stages absent,
             (c) reasoning is retrievable from run.artifact and from the StageResult.

    Roadmap is patched to a stub (no LLM call) so the test touches only the
    orchestrator halt logic, not Bridge / DevSandbox / Review LLM quality.
    Dryrun is patched to be the halting stage (output.status = needs_clarification).
    """
    async def _stub_roadmap(state: dict) -> dict:
        state["roadmap"] = "1. Stub checklist for orchestrator halt test"
        return state

    async def _nc_dryrun(state: dict) -> dict:
        state["dryrun"] = {
            "status": "needs_clarification",
            "reasoning": "Budget parameters absent; cost estimate not possible.",
        }
        return state

    with (
        patch("cameleon.stages._02_roadmap.run", new=_stub_roadmap),
        patch("cameleon.stages._03_dryrun.run", new=_nc_dryrun),
    ):
        run = await run_task(TaskSpec(goal="some underspecified task"))

    # (a) final_status is needs_clarification — NOT rejected, NOT failed
    assert run.final_status == "needs_clarification"

    # (b) pipeline halted at dryrun; toolkit and all later stages never ran
    stage_names = [s.stage for s in run.stages]
    assert "dryrun" in stage_names
    assert "toolkit" not in stage_names
    assert "review" not in stage_names
    assert "deploy" not in stage_names

    # (c) reasoning is retrievable for the CLI and dashboard
    assert run.artifact == {
        "stage": "dryrun",
        "reasoning": "Budget parameters absent; cost estimate not possible.",
    }
    dryrun_sr = next(s for s in run.stages if s.stage == "dryrun")
    assert dryrun_sr.status == "needs_clarification"
    assert dryrun_sr.reasoning == "Budget parameters absent; cost estimate not possible."
