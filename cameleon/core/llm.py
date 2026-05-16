import json
import os
from typing import Type, TypeVar

from anthropic import AsyncAnthropic
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()

_client: AsyncAnthropic | None = None

T = TypeVar("T", bound=BaseModel)


def get_client() -> AsyncAnthropic:
    global _client
    if _client is None:
        _client = AsyncAnthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
    return _client


async def ask(
    prompt: str,
    system: str = "",
    model: str = "claude-sonnet-4-5",
    max_tokens: int = 2000,
) -> str:
    kwargs: dict = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": prompt}],
    }
    if system:
        kwargs["system"] = system
    response = await get_client().messages.create(**kwargs)
    return response.content[0].text


def _strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


async def ask_json(
    prompt: str,
    schema: Type[T],
    system: str = "",
    model: str = "claude-sonnet-4-5",
) -> T:
    schema_hint = json.dumps(schema.model_json_schema(), indent=2)
    injected = (
        system
        + f"\nRespond ONLY with valid JSON matching this schema:\n{schema_hint}\n"
        "Do not include any other text or markdown fences."
    )
    for attempt in range(2):
        text = await ask(prompt, system=injected, model=model)
        try:
            return schema.model_validate_json(_strip_fences(text))
        except Exception:
            if attempt == 1:
                raise ValueError(
                    f"ask_json failed after 2 attempts. Last response: {text!r}"
                )
    raise ValueError("ask_json: unreachable")
