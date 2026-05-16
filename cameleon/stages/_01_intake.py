from cameleon.core.models import TaskSpec


async def run(state: dict) -> dict:
    task: TaskSpec = state["task"]
    normalized = task.goal.strip()
    if not normalized:
        raise ValueError("goal must not be empty or whitespace")
    state["intake"] = {
        "normalized_goal": normalized,
        "input_keys": list(task.inputs.keys()),
        "domain": task.domain,
    }
    return state
