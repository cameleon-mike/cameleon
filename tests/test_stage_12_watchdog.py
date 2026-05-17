from datetime import datetime
from cameleon.core.models import TaskSpec
from cameleon.stages._12_watchdog import run


async def test_deployed_state_yields_healthy():
    state = {"task": TaskSpec(goal="add"), "deploy": {"deployed_at": "2026-05-17T10:00:00+00:00"}}
    result = await run(state)
    assert result["watchdog"]["healthy"] is True
    datetime.fromisoformat(result["watchdog"]["checked_at"])


async def test_skipped_deploy_yields_unhealthy():
    state = {"task": TaskSpec(goal="add"), "deploy": {"deployed_at": None, "skipped": True}}
    result = await run(state)
    assert result["watchdog"]["healthy"] is False
    assert result["watchdog"]["note"] == "nothing deployed"
    datetime.fromisoformat(result["watchdog"]["checked_at"])
