from cameleon.core.db import load_run
from cameleon.core.models import TaskSpec
from cameleon.orchestrator import STAGES, run_task


async def test_happy_path_12_stages_deployed():
    run = await run_task(TaskSpec(goal="test task"))
    assert run.final_status == "deployed"
    assert len(run.stages) == 12
    assert all(s.status == "pass" for s in run.stages)


async def test_run_persisted_and_loadable():
    run = await run_task(TaskSpec(goal="persisted task"))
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
