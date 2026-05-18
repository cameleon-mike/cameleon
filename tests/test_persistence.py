import os

import pytest

from cameleon.core.db import init_db, load_run
from cameleon.core.external import CALL_LOG
from cameleon.core.models import TaskSpec
from cameleon.orchestrator import run_task

pytestmark = pytest.mark.skipif(
    not os.getenv("ANTHROPIC_API_KEY"),
    reason="ANTHROPIC_API_KEY not set",
)


async def test_run_is_fully_reloadable_from_db():
    """Proves the S5 amnesia is fixed: bridge code and sandbox output are recoverable
    from the DB without re-running any stage.

    UPDATED from Session-6 version: TaskSpec now carries an explicit `expected`.
    Anticipated L2 collateral, identical to the espresso e2e fix in L2.1.2:
    Review L2 (D6 active) requires a verifiable criterion — without it the judge
    emits needs_clarification and the pipeline halts before deploy, so the
    persistence reload assertions below never run. The persistence mechanism
    itself was always intact; this is not a regression.
    """
    await init_db()
    before_count = len(CALL_LOG)

    task = TaskSpec(
        goal="Should I buy a DeLonghi PrimaDonna Soul in very good condition for 450 EUR, resale estimate 900?",
        expected=(
            "score_espresso_deal returns a dict containing: verdict ('BUY' or 'SKIP'), "
            "cout_total (total acquisition cost), seuil (cost ceiling), and net_return_eur."
        ),
    )
    run = await run_task(task)
    assert run.final_status == "deployed"

    # Reload the run cold from the DB
    reloaded = await load_run(run.id)
    assert reloaded.final_status == "deployed"
    assert len(reloaded.stages) == 12

    # (a) Bridge code is recoverable from the reloaded Run — S5 amnesia fixed
    bridge = next(s for s in reloaded.stages if s.stage == "bridge")
    assert "code" in bridge.output, "bridge.output missing 'code' key"
    assert len(bridge.output["code"]) > 0, "bridge code is empty"

    # (b) Sandbox output is recoverable from the reloaded Run
    sandbox = next(s for s in reloaded.stages if s.stage == "devsandbox")
    assert "output" in sandbox.output, "sandbox.output missing 'output' key"

    # (c) CALL_LOG entries from this run carry the correct run_id (light win a)
    run_entries = CALL_LOG[before_count:]
    assert len(run_entries) > 0, "no external calls were logged for this run"
    assert any(
        e.get("run_id") == str(run.id) for e in run_entries
    ), f"no CALL_LOG entry carries run_id={run.id}"
