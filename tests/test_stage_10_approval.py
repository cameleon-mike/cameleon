from cameleon.core.models import TaskSpec
from cameleon.stages._10_approval import run


def _base_state():
    return {
        "task": TaskSpec(goal="add"),
        "review": {"status": "pass"},
        "harden": {"clean": True, "flags": []},
    }


async def test_review_pass_and_clean_grants_approval():
    result = await run(_base_state())
    assert result["approval"]["granted"] is True


async def test_review_fail_denies_approval():
    state = _base_state()
    state["review"] = {"status": "fail", "reason": "sandbox error"}
    result = await run(state)
    assert result["approval"]["granted"] is False


async def test_harden_not_clean_denies_approval():
    state = _base_state()
    state["harden"] = {"clean": False, "flags": ["os.system"]}
    result = await run(state)
    assert result["approval"]["granted"] is False
