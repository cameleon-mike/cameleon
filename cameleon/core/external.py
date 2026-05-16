import inspect
import time
from datetime import datetime, timezone
from typing import Any

from rich.console import Console

CALL_LOG: list[dict] = []

_console = Console()


async def external_call(
    kind: str, fn, *args, meta: dict | None = None, **kwargs
) -> Any:
    """Single gate for every out-of-process call (LLM, future APIs).
    Logs: kind, elapsed_ms, ok/err. Returns fn's result. Re-raises on error after logging."""
    start = time.perf_counter()
    ok = False
    error_str: str | None = None
    try:
        if inspect.iscoroutinefunction(fn):
            result = await fn(*args, **kwargs)
        else:
            result = fn(*args, **kwargs)
        ok = True
        return result
    except Exception as exc:
        error_str = str(exc)
        raise
    finally:
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        entry: dict = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "kind": kind,
            "elapsed_ms": elapsed_ms,
            "ok": ok,
            "error": error_str,
        }
        if meta is not None:
            entry["meta"] = meta
        CALL_LOG.append(entry)
        if ok:
            _console.log(
                f"[green]external_call[/green] kind={kind!r} elapsed_ms={elapsed_ms} ok=True"
            )
        else:
            _console.log(
                f"[red]external_call[/red] kind={kind!r} elapsed_ms={elapsed_ms} "
                f"ok=False error={error_str!r}"
            )
