from cameleon.core import external
from cameleon.core.models import TaskSpec
from cameleon.optimize import proposals, router
from cameleon.optimize.observer import summarize


def test_router_returns_default_model():
    task = TaskSpec(goal="test")
    assert router.route(task) == "claude-sonnet-4-5"


def test_observer_summarizes_call_log():
    original = external.CALL_LOG[:]
    external.CALL_LOG.clear()

    summary = summarize()
    assert summary == {"total": 0, "successes": 0, "failures": 0, "avg_elapsed_ms": 0}

    external.CALL_LOG.append({"kind": "llm", "elapsed_ms": 120, "ok": True, "error": None})
    external.CALL_LOG.append({"kind": "llm", "elapsed_ms": 80, "ok": False, "error": "timeout"})
    summary = summarize()
    assert summary["total"] == 2
    assert summary["successes"] == 1
    assert summary["failures"] == 1
    assert summary["avg_elapsed_ms"] == 100

    external.CALL_LOG.clear()
    external.CALL_LOG.extend(original)


def test_proposals_returns_list():
    result = proposals.propose()
    assert isinstance(result, list)
