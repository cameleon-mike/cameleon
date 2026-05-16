import pytest
from cameleon.core.models import TaskSpec
from cameleon.stages._01_intake import run


async def test_empty_goal_raises():
    state = {"task": TaskSpec(goal="")}
    with pytest.raises(ValueError, match="empty"):
        await run(state)


async def test_whitespace_goal_raises():
    state = {"task": TaskSpec(goal="   ")}
    with pytest.raises(ValueError, match="empty"):
        await run(state)


async def test_goal_is_trimmed():
    state = {"task": TaskSpec(goal="  add 2 and 3  ")}
    result = await run(state)
    assert result["intake"]["normalized_goal"] == "add 2 and 3"


async def test_domain_carried_through():
    state = {"task": TaskSpec(goal="test", domain="finance")}
    result = await run(state)
    assert result["intake"]["domain"] == "finance"
