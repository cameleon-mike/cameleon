from cameleon.core.models import TaskSpec
from cameleon.stages._11_deploy import run


async def test_approval_granted_sets_timestamp():
    state = {"task": TaskSpec(goal="add"), "approval": {"granted": True}}
    result = await run(state)
    assert result["deploy"]["deployed_at"] is not None
    # verify it parses as a valid ISO timestamp
    from datetime import datetime
    datetime.fromisoformat(result["deploy"]["deployed_at"])


async def test_approval_not_granted_skips_deploy():
    state = {"task": TaskSpec(goal="add"), "approval": {"granted": False, "reason": "review failed"}}
    result = await run(state)
    assert result["deploy"]["deployed_at"] is None
    assert result["deploy"]["skipped"] is True
