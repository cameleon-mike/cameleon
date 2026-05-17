from cameleon.core.models import TaskSpec
from cameleon.stages._09_harden import run


async def test_clean_code_yields_clean_true():
    state = {"task": TaskSpec(goal="add"), "bridge": {"code": "result = 2 + 3"}}
    result = await run(state)
    assert result["harden"]["clean"] is True
    assert result["harden"]["flags"] == []


async def test_dangerous_code_flagged():
    state = {"task": TaskSpec(goal="shell"), "bridge": {"code": 'os.system("ls")'}}
    result = await run(state)
    assert result["harden"]["clean"] is False
    assert "os.system" in result["harden"]["flags"]
