from cameleon.core.models import TaskSpec

_ESTIMATE = {"steps": 5, "cost_eur": 0.02, "seconds": 30}


async def run(state: dict) -> dict:
    task: TaskSpec = state["task"]
    budget = task.budget
    exceeded = []
    if _ESTIMATE["steps"] > budget.max_steps:
        exceeded.append("max_steps")
    if _ESTIMATE["cost_eur"] > budget.max_cost_eur:
        exceeded.append("max_cost_eur")
    if _ESTIMATE["seconds"] > budget.max_seconds:
        exceeded.append("max_seconds")
    state["dryrun"] = {
        "estimate": _ESTIMATE.copy(),
        "status": "fail" if exceeded else "pass",
        "exceeded": exceeded,
    }
    return state
