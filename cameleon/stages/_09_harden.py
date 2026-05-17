import re

_DANGEROUS = ["os.system", "subprocess", "eval(", "__import__", "open("]


async def run(state: dict) -> dict:
    code = state.get("bridge", {}).get("code", "")
    flags = [p for p in _DANGEROUS if re.search(re.escape(p), code)]
    state["harden"] = {"flags": flags, "clean": len(flags) == 0}
    return state
