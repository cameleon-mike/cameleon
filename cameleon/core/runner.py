import contextlib
import io
import time
from typing import Protocol, runtime_checkable

from pydantic import BaseModel


class RunResult(BaseModel):
    ok: bool
    output: str = ""
    error: str = ""
    elapsed_ms: int = 0


@runtime_checkable
class Runner(Protocol):
    async def run(self, code: str, context: dict) -> RunResult: ...


class PythonRunner:
    """L1: eval/exec in a restricted local namespace.
    # TODO L2: replace with sandboxed subprocess / container."""

    async def run(self, code: str, context: dict) -> RunResult:
        start = time.perf_counter()
        out_buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(out_buf):
                exec(code, {}, context)  # noqa: S102
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            return RunResult(ok=True, output=out_buf.getvalue(), elapsed_ms=elapsed_ms)
        except Exception as exc:
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            return RunResult(
                ok=False,
                error=f"{type(exc).__name__}: {exc}",
                output=out_buf.getvalue(),
                elapsed_ms=elapsed_ms,
            )
