from cameleon.core import external


def summarize() -> dict:
    log = external.CALL_LOG
    total = len(log)
    successes = sum(1 for e in log if e.get("ok"))
    failures = total - successes
    avg_ms = int(sum(e.get("elapsed_ms", 0) for e in log) / total) if total else 0
    return {
        "total": total,
        "successes": successes,
        "failures": failures,
        "avg_elapsed_ms": avg_ms,
    }
