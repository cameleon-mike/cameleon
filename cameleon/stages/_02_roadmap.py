from cameleon.core import external
from cameleon.core.llm import ask
from cameleon.core.models import TaskSpec


async def run(state: dict) -> dict:
    task: TaskSpec = state["task"]
    goal = state.get("intake", {}).get("normalized_goal", task.goal)
    checklist = await external.external_call(
        "llm",
        ask,
        f"Break the following goal into a concise numbered checklist of steps:\n\n{goal}",
        system="Return only the checklist, no introduction or closing remarks.",
    )
    state["roadmap"] = checklist
    return state
