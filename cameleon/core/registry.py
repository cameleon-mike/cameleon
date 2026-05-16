import inspect
from dataclasses import dataclass
from typing import Callable

_REGISTRY: dict[str, "Tool"] = {}


@dataclass
class Tool:
    name: str
    description: str
    func: Callable
    category: str
    signature: inspect.Signature


def tool(category: str = "misc"):
    def decorator(func: Callable) -> Callable:
        doc = func.__doc__ or ""
        first_line = doc.strip().splitlines()[0].strip() if doc.strip() else ""
        _REGISTRY[func.__name__] = Tool(
            name=func.__name__,
            description=first_line,
            func=func,
            category=category,
            signature=inspect.signature(func),
        )
        return func
    return decorator


def get_tool(name: str) -> Tool | None:
    return _REGISTRY.get(name)


def list_tools(category: str | None = None) -> list[Tool]:
    if category is None:
        return list(_REGISTRY.values())
    return [t for t in _REGISTRY.values() if t.category == category]


def tool_manifest(names: list[str]) -> list[dict]:
    result = []
    for name in names:
        t = _REGISTRY.get(name)
        if t:
            result.append({
                "name": t.name,
                "description": t.description,
                "category": t.category,
                "signature": str(t.signature),
            })
    return result
