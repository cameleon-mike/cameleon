from cameleon.core.models import TaskSpec
from cameleon.stages._08_staging import run


async def test_good_code_reruns_and_passes():
    state = {"task": TaskSpec(goal="add"), "bridge": {"code": "result = 2 + 3"}}
    result = await run(state)
    assert result["staging"]["status"] == "pass"


async def test_broken_code_yields_fail_no_exception():
    state = {"task": TaskSpec(goal="divide"), "bridge": {"code": "1/0"}}
    result = await run(state)
    assert result["staging"]["status"] == "fail"
    assert "ZeroDivision" in result["staging"]["reason"]
