from cameleon.core.runner import PythonRunner

_runner = PythonRunner()


async def run(state: dict) -> dict:
    code = state["bridge"]["code"]
    result = await _runner.run(code, {})
    state["sandbox"] = result.model_dump()
    return state
