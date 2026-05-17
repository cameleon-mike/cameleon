from cameleon.core.models import TaskSpec
from cameleon.stages._07_review import run


async def test_sandbox_ok_true_yields_pass():
    state = {
        "task": TaskSpec(goal="add"),
        "sandbox": {"ok": True, "output": "5", "error": "", "elapsed_ms": 1},
    }
    result = await run(state)
    assert result["review"]["status"] == "pass"


async def test_sandbox_ok_false_yields_fail():
    state = {
        "task": TaskSpec(goal="divide"),
        "sandbox": {"ok": False, "output": "", "error": "ZeroDivisionError: division by zero", "elapsed_ms": 1},
    }
    result = await run(state)
    assert result["review"]["status"] == "fail"
    assert "ZeroDivision" in result["review"]["reason"]
