import os

import pytest

if not os.environ.get("ANTHROPIC_API_KEY"):
    pytest.skip("ANTHROPIC_API_KEY not set", allow_module_level=True)

from pydantic import BaseModel, field_validator

from cameleon.core.llm import ask, ask_json


class Color(BaseModel):
    name: str
    hex: str


class AlwaysInvalid(BaseModel):
    value: str

    @field_validator("value")
    @classmethod
    def _always_fail(cls, v: str) -> str:
        raise ValueError("always fails")


async def test_ask_returns_ok():
    result = await ask("Reply with the single word: OK")
    assert "OK" in result


async def test_ask_json_returns_valid_color():
    result = await ask_json("Return a color object for the color red.", Color)
    assert isinstance(result, Color)
    assert result.name
    assert result.hex


async def test_ask_json_impossible_raises_value_error():
    with pytest.raises(ValueError):
        await ask_json("Return something.", AlwaysInvalid)
