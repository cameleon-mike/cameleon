from cameleon.core.runner import PythonRunner

_runner = PythonRunner()


async def run(state: dict) -> dict:
    code = state["bridge"]["code"]
    result = await _runner.run(code, {})
    if result.ok:
        state["staging"] = {"status": "pass", "output": result.output}
    else:
        state["staging"] = {"status": "fail", "reason": result.error}
    return state
