import cameleon  # noqa: F401 — registers tools.examples
from cameleon.core.models import TaskSpec
from cameleon.core.registry import list_tools
from cameleon.stages._04_toolkit import run


async def test_toolkit_length_matches_registry():
    state = {"task": TaskSpec(goal="test")}
    result = await run(state)
    assert len(result["toolkit"]["available"]) == len(list_tools())


async def test_toolkit_contains_known_tools():
    state = {"task": TaskSpec(goal="test")}
    result = await run(state)
    names = result["toolkit"]["available"]
    assert "add" in names
    assert "upper" in names
    assert "estimate_resale_margin" in names
