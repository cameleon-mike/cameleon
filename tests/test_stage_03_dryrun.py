from cameleon.core.models import Budget, TaskSpec
from cameleon.stages._03_dryrun import run


async def test_default_budget_passes():
    state = {"task": TaskSpec(goal="test")}
    result = await run(state)
    assert result["dryrun"]["status"] == "pass"
    assert result["dryrun"]["exceeded"] == []


async def test_tiny_budget_fails():
    state = {"task": TaskSpec(goal="test", budget=Budget(max_cost_eur=0.001))}
    result = await run(state)
    assert result["dryrun"]["status"] == "fail"
    assert "max_cost_eur" in result["dryrun"]["exceeded"]
