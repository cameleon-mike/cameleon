async def run(state: dict) -> dict:
    sandbox = state.get("sandbox", {})
    if sandbox.get("ok"):
        state["review"] = {"status": "pass", "sandbox_output": sandbox.get("output", "")}
    else:
        state["review"] = {"status": "fail", "reason": sandbox.get("error", "sandbox did not succeed")}
    return state
