import re

from cameleon.core import external
from cameleon.core.llm import ask
from cameleon.core.models import TaskSpec
from cameleon.core.registry import list_tools, tool_manifest


def _strip_fences(code: str) -> str:
    code = code.strip()
    if code.startswith("```"):
        code = re.sub(r"^```[a-z]*\n?", "", code)
        code = re.sub(r"\n?```$", "", code)
    return code.strip()


async def run(state: dict) -> dict:
    task: TaskSpec = state["task"]
    goal = state.get("intake", {}).get("normalized_goal", task.goal)

    all_names = [t.name for t in list_tools()]
    manifest = tool_manifest(all_names)
    manifest_lines = "\n".join(
        f"  {entry['name']}{entry['signature']} — {entry['description']}"
        for entry in manifest
    )

    prompt = (
        f"Goal: {goal}\n\n"
        f"Available tools (all importable from tools.examples):\n{manifest_lines}\n\n"
        "Write Python code that:\n"
        "1. Imports the most relevant tool from tools.examples\n"
        "2. Calls it with the correct arguments extracted from the goal\n"
        "3. Assigns the return value to a variable named `result`\n"
        "4. Prints the result with: print(result)\n\n"
        "Return ONLY the Python code — no markdown fences, no explanations."
    )

    system = (
        "You are a Python code generator. "
        "You MUST call one of the listed tools — never improvise arithmetic or invent your own logic. "
        "The code must: import the tool from tools.examples, call it with correct arguments, "
        "assign the return value to `result`, then print(result). "
        "No markdown fences, no comments, no explanations."
    )

    code = await external.external_call("llm", ask, prompt, system=system)
    state["bridge"] = {"code": _strip_fences(code)}
    return state
