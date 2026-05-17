from datetime import datetime, timezone


async def run(state: dict) -> dict:
    checked_at = datetime.now(timezone.utc).isoformat()
    deployed_at = state.get("deploy", {}).get("deployed_at")
    if deployed_at is not None:
        state["watchdog"] = {"healthy": True, "checked_at": checked_at}
    else:
        state["watchdog"] = {"healthy": False, "checked_at": checked_at, "note": "nothing deployed"}
    return state
