import os

import pytest

if not os.environ.get("ANTHROPIC_API_KEY"):
    pytest.skip("ANTHROPIC_API_KEY not set", allow_module_level=True)

from cameleon.core.models import TaskSpec
from cameleon.stages._02_roadmap import run


async def test_roadmap_is_nonempty_string():
    state = {
        "task": TaskSpec(goal="add 2 and 3"),
        "intake": {"normalized_goal": "add 2 and 3", "input_keys": [], "domain": "generic"},
    }
    result = await run(state)
    assert isinstance(result["roadmap"], str)
    assert len(result["roadmap"].strip()) > 0
