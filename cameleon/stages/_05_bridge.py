from cameleon.core import external
from cameleon.core.llm import ask
from cameleon.core.models import TaskSpec


async def run(state: dict) -> dict:
    task: TaskSpec = state["task"]
    goal = state.get("intake", {}).get("normalized_goal", task.goal)
    code = await external.external_call(
        "llm",
        ask,
        f"Write a single-line Python expression that computes the following goal:\n\n{goal}\n\nReturn only the expression, nothing else.",
        system="You are a Python expert. Respond with exactly one line of valid Python — no imports, no comments, no markdown.",
    )
    state["bridge"] = {"code": code.strip()}
    return state
