from cameleon.core.models import TaskSpec
from cameleon.stages._06_devsandbox import run


async def test_good_code_ok_true():
    state = {"task": TaskSpec(goal="add 2 and 3"), "bridge": {"code": "result = 2 + 3"}}
    result = await run(state)
    assert result["sandbox"]["ok"] is True


async def test_broken_code_ok_false_no_exception():
    state = {"task": TaskSpec(goal="divide"), "bridge": {"code": "1/0"}}
    result = await run(state)
    assert result["sandbox"]["ok"] is False
    assert "ZeroDivision" in result["sandbox"]["error"]
