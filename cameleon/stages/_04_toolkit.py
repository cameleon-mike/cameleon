import cameleon  # noqa: F401 — ensures tools.examples is registered
from cameleon.core.registry import list_tools


async def run(state: dict) -> dict:
    state["toolkit"] = {"available": [t.name for t in list_tools()]}
    return state
