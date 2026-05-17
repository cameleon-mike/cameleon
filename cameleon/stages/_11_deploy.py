from datetime import datetime, timezone


async def run(state: dict) -> dict:
    if state.get("approval", {}).get("granted") is True:
        state["deploy"] = {"deployed_at": datetime.now(timezone.utc).isoformat()}
    else:
        state["deploy"] = {"deployed_at": None, "skipped": True}
    return state
