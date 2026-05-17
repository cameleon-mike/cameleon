async def run(state: dict) -> dict:
    review_pass = state.get("review", {}).get("status") == "pass"
    harden_clean = state.get("harden", {}).get("clean") is True

    if review_pass and harden_clean:
        state["approval"] = {"granted": True, "reason": "review passed and code is clean"}
    elif not review_pass:
        state["approval"] = {"granted": False, "reason": "review did not pass"}
    else:
        state["approval"] = {"granted": False, "reason": "harden flagged dangerous patterns"}
    return state
