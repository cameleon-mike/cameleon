import cameleon  # noqa: F401 — ensures tools.examples is imported and tools are registered

from cameleon.core.registry import get_tool, list_tools, tool_manifest


def test_three_tools_registered():
    assert len(list_tools()) == 3


def test_get_tool_hit_and_miss():
    assert get_tool("add") is not None
    assert get_tool("nonexistent") is None


def test_list_tools_math_category_len_one():
    assert len(list_tools("math")) == 1


def test_tool_manifest_contains_add_and_upper():
    manifest = tool_manifest(["add", "upper"])
    names = [entry["name"] for entry in manifest]
    assert "add" in names
    assert "upper" in names


def test_add_func_returns_five():
    assert get_tool("add").func(2, 3) == 5
